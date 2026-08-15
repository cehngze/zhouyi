"""
认证服务 (已重构为 SQLAlchemy ORM)
注册/登录/令牌管理

JWT 令牌签发、刷新、过期处理
密码加密存储 (bcrypt)
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select, or_, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from zhouyi.utils.logger import logger
from zhouyi.config import (
    JWT_SECRET_KEY, JWT_ALGORITHM,
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES, JWT_REFRESH_TOKEN_EXPIRE_DAYS,
)
from zhouyi.auth.models import PermissionLevel, User, PERMISSION_MATRIX
from zhouyi.foundation.database import SessionLocal, DBUser, DBRefreshToken

# Bearer token 安全方案
security = HTTPBearer(auto_error=False)


class AuthService:
    """认证服务"""

    def __init__(self):
        # 数据库初始化由 foundation.init_foundation 统一触发
        pass

    # ============================================
    # 用户注册
    # ============================================
    def register(self, username: str, password: str,
                 email: str = None, phone: str = None) -> Optional[User]:
        """用户注册"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        password_hash = pwd_context.hash(password)

        db = SessionLocal()
        try:
            user = DBUser(
                username=username,
                email=email or None,
                phone=phone or None,
                password_hash=password_hash,
                permission_level=PermissionLevel.FREE.value,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            logger.info(f"用户注册成功: {username} (id={user.id})")
            return User(
                id=user.id, username=username,
                email=email, phone=phone,
                password_hash=password_hash,
                permission_level=PermissionLevel.FREE,
            )
        except IntegrityError as e:
            db.rollback()
            # IntegrityError 对应 UNIQUE 冲突(用户名/邮箱/手机号已存在)
            logger.error(f"注册失败(用户名/邮箱/手机号已存在): {e}")
            return None
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"注册失败: {e}")
            return None
        finally:
            db.close()

    # ============================================
    # 用户登录
    # ============================================
    def login(self, username: str, password: str) -> Optional[dict]:
        """用户登录"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        db = SessionLocal()
        try:
            stmt = select(DBUser).where(
                or_(
                    DBUser.username == username,
                    DBUser.email == username,
                    DBUser.phone == username,
                )
            )
            row = db.execute(stmt).scalars().first()
        except SQLAlchemyError as e:
            logger.error(f"登录查询失败: {e}")
            db.close()
            return None
        finally:
            db.close()

        if not row:
            logger.warning(f"登录失败(用户不存在): {username}")
            return None

        if not pwd_context.verify(password, row.password_hash):
            logger.warning(f"登录失败(密码错误): {username}")
            return None

        user = self._row_to_user(row)

        access_token = self._create_token(user, "access")
        refresh_jti = uuid.uuid4().hex
        refresh_token = self._create_token(user, "refresh", jti=refresh_jti)
        self._store_refresh_token(
            user.id,
            refresh_jti,
            datetime.utcnow() + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS),
        )

        logger.info(f"用户登录成功: {username}")
        return {
            "user": user,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    # ============================================
    # 令牌验证
    # ============================================
    def verify_token(self, token: str) -> Optional[User]:
        """验证 JWT 令牌"""
        from jose import jwt, JWTError
        try:
            payload = jwt.decode(
                token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM]
            )
            if payload.get("type") != "access":
                return None

            user_id = payload.get("sub")
            if not user_id:
                return None

            db = SessionLocal()
            try:
                stmt = select(DBUser).where(DBUser.id == int(user_id))
                row = db.execute(stmt).scalars().first()
            finally:
                db.close()

            if not row:
                return None

            return self._row_to_user(row)
        except JWTError as e:
            logger.error(f"令牌验证失败: {e}")
            return None

    def _create_token(self, user: User, token_type: str = "access", jti: str = None) -> str:
        """创建 JWT 令牌"""
        from jose import jwt

        if token_type == "access":
            expire = datetime.utcnow() + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
        else:
            expire = datetime.utcnow() + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS)

        payload = {
            "sub": str(user.id),
            "username": user.username,
            "permission_level": user.permission_level.value,
            "type": token_type,
            "exp": expire,
        }
        if token_type == "refresh":
            payload["jti"] = jti or uuid.uuid4().hex
        return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

    @staticmethod
    def _store_refresh_token(user_id: int, jti: str, expires_at: datetime) -> None:
        """落库一条 refresh token（用于吊销/轮换校验）"""
        db = SessionLocal()
        try:
            db.add(DBRefreshToken(
                user_id=user_id, jti=jti, expires_at=expires_at, revoked=0,
            ))
            db.commit()
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"保存 refresh token 失败: {e}")
        finally:
            db.close()

    def revoke_all_refresh_tokens(self, user_id: int) -> None:
        """吊销某用户全部 refresh token（改密码/安全事件时使用）"""
        db = SessionLocal()
        try:
            db.execute(
                update(DBRefreshToken)
                .where(
                    DBRefreshToken.user_id == user_id,
                    DBRefreshToken.revoked == 0,
                )
                .values(revoked=1)
            )
            db.commit()
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"吊销 refresh token 失败: {e}")
        finally:
            db.close()

    # ============================================
    # DBUser 行 → Pydantic User 转换
    # ============================================
    @staticmethod
    def _row_to_user(row: DBUser) -> User:
        """将 DBUser ORM 行转换为 Pydantic User（含新字段）"""
        try:
            purchased = json.loads(row.purchased_engines) if row.purchased_engines else []
        except (json.JSONDecodeError, TypeError):
            purchased = []
        return User(
            id=row.id,
            username=row.username,
            email=row.email,
            phone=row.phone,
            permission_level=PermissionLevel(row.permission_level),
            subscription_expires=row.subscription_expires.isoformat() if row.subscription_expires else None,
            purchased_engines=purchased,
        )

    # ============================================
    # 更新用户资料
    # ============================================
    def update_profile(self, user_id: int, email: str = None, phone: str = None) -> Optional[User]:
        """更新用户资料（邮箱/手机号）"""
        db = SessionLocal()
        try:
            stmt = select(DBUser).where(DBUser.id == user_id)
            row = db.execute(stmt).scalars().first()
            if not row:
                return None
            if email is not None:
                row.email = email or None
            if phone is not None:
                row.phone = phone or None
            db.commit()
            db.refresh(row)
            return self._row_to_user(row)
        except IntegrityError:
            db.rollback()
            return None
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"更新资料失败: {e}")
            return None
        finally:
            db.close()

    # ============================================
    # 修改密码
    # ============================================
    def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        """修改密码（需验证旧密码）"""
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

        db = SessionLocal()
        try:
            stmt = select(DBUser).where(DBUser.id == user_id)
            row = db.execute(stmt).scalars().first()
            if not row:
                return False
            if not pwd_context.verify(old_password, row.password_hash):
                return False
            row.password_hash = pwd_context.hash(new_password)
            db.commit()
            # 修改密码后吊销所有 refresh token，强制其他设备重新登录
            self.revoke_all_refresh_tokens(user_id)
            return True
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"修改密码失败: {e}")
            return False
        finally:
            db.close()

    # ============================================
    # 刷新令牌
    # ============================================
    def refresh_access_token(self, refresh_token: str) -> Optional[dict]:
        """用 refresh_token 换取新的 access_token（旧 refresh token 轮换作废）"""
        from jose import jwt, JWTError
        try:
            payload = jwt.decode(refresh_token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            if payload.get("type") != "refresh":
                return None
            user_id = payload.get("sub")
            jti = payload.get("jti")
            if not user_id or not jti:
                return None

            db = SessionLocal()
            user = None
            try:
                stmt = select(DBUser).where(DBUser.id == int(user_id))
                user_row = db.execute(stmt).scalars().first()
                token_row = (
                    db.execute(select(DBRefreshToken).where(DBRefreshToken.jti == jti))
                    .scalars()
                    .first()
                )
                if token_row is None:
                    return None
                if not user_row:
                    return None
                # 在会话内先完成用户转换，避免 commit 后属性过期
                user = self._row_to_user(user_row)
                if token_row.revoked:
                    # 已吊销令牌被重放：吊销该用户全部会话
                    self.revoke_all_refresh_tokens(int(user_id))
                    return None
                if not token_row.expires_at or token_row.expires_at < datetime.utcnow():
                    db.execute(
                        update(DBRefreshToken)
                        .where(DBRefreshToken.id == token_row.id)
                        .values(revoked=1)
                    )
                    db.commit()
                    return None
                # 轮换：作废旧 refresh token
                db.execute(
                    update(DBRefreshToken)
                    .where(DBRefreshToken.id == token_row.id)
                    .values(revoked=1)
                )
                db.commit()
            finally:
                db.close()

            if not user:
                return None
            new_access = self._create_token(user, "access")
            new_jti = uuid.uuid4().hex
            new_refresh = self._create_token(user, "refresh", jti=new_jti)
            self._store_refresh_token(
                user.id,
                new_jti,
                datetime.utcnow() + timedelta(days=JWT_REFRESH_TOKEN_EXPIRE_DAYS),
            )
            return {
                "access_token": new_access,
                "refresh_token": new_refresh,
                "token_type": "bearer",
            }
        except JWTError as e:
            logger.error(f"刷新令牌失败: {e}")
            return None

    def revoke_refresh_token(self, refresh_token: str) -> bool:
        """吊销单个 refresh token（退出登录）"""
        from jose import jwt, JWTError
        try:
            payload = jwt.decode(refresh_token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
            if payload.get("type") != "refresh":
                return False
            jti = payload.get("jti")
            if not jti:
                return False
            db = SessionLocal()
            try:
                result = db.execute(
                    update(DBRefreshToken)
                    .where(DBRefreshToken.jti == jti, DBRefreshToken.revoked == 0)
                    .values(revoked=1)
                )
                db.commit()
                return bool(result.rowcount and result.rowcount > 0)
            finally:
                db.close()
        except JWTError:
            return False


# 单例
auth_service = AuthService()


# ============================================
# FastAPI 依赖注入：从 Bearer token 获取当前用户
# ============================================
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    """FastAPI 依赖：从 Authorization header 解析 JWT 并返回 User。
    未登录或 token 无效时抛 401。"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未提供认证令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = auth_service.verify_token(credentials.credentials)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="令牌无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Optional[User]:
    """FastAPI 依赖：可选认证，未登录返回 None（用于演示模式兼容）"""
    if not credentials:
        return None
    return auth_service.verify_token(credentials.credentials)
