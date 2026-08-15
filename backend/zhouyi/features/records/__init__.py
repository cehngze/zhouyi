"""记录管理 — 统一记录、标签、搜索、收藏"""

from zhouyi.foundation.data_manager.storage import storage


class RecordManager:
    """排盘记录管理器"""

    def __init__(self):
        self.storage = storage

    def save(self, user_id: int, engine_type: str, input_data: dict,
             result_data: dict = None, analysis_data: dict = None,
             report_data: dict = None, question: str = "",
             tags: str = "", customer_id: int = None,
             is_public: int = 0) -> int:
        """保存排盘记录"""
        return self.storage.save_record(
            user_id, engine_type, input_data, result_data,
            analysis_data, report_data, question, tags,
            customer_id=customer_id, is_public=is_public,
        )

    def list_records(self, user_id: int, engine_type: str = None,
                     customer_id: int = None,
                     limit: int = 50, offset: int = 0) -> list:
        """获取记录列表"""
        return self.storage.get_records(
            user_id, engine_type, customer_id=customer_id, limit=limit, offset=offset
        )

    def delete(self, record_id: int, user_id: int) -> bool:
        """删除记录"""
        return self.storage.delete_record(record_id, user_id)

    def search(self, user_id: int, keyword: str = "",
               engine_type: str = None) -> list:
        """搜索记录"""
        records = self.storage.get_records(user_id, engine_type, limit=200)
        if not keyword:
            return records
        return [
            r for r in records
            if keyword in (r.get("question", "") or "")
            or keyword in (r.get("tags", "") or "")
            or keyword in (r.get("engine_type", "") or "")
        ]

    def list_public(self, engine_type: str = None, keyword: str = None,
                    limit: int = 50, offset: int = 0) -> list:
        """云案例公开列表"""
        return self.storage.get_public_records(
            engine_type=engine_type, keyword=keyword, limit=limit, offset=offset,
        )

    def set_public(self, record_id: int, user_id: int, is_public: bool) -> bool:
        """作者本人分享 / 取消分享"""
        return self.storage.set_record_public(
            record_id, user_id, 1 if is_public else 0,
        )


record_manager = RecordManager()
