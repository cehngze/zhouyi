# 紫微迁移来源与第三方归属

## 来源代码

来源仓库： https://github.com/cehngze/ziwei-doushu

来源提交：`ff9a1470ebe652e57b9d690f5d01db9a04f47aae`。

MIT，Copyright (c) 2026 紫微研究。完整原始许可保留在 `services/ziwei/SOURCE-LICENSE` 与 `frontend/src/components/ziwei/source/LICENSE`。原始/迁移文件的 SHA256 和对应关系见 `ziwei-source-manifest.json`；适配情况见 `ziwei-frontend-adaptations.md`。

## 迁移直接依赖

| 依赖 | 此次锁定版本 | 许可证 | 用途 |
| --- | --- | --- | --- |
| iztro | 2.6.1 | MIT | 来源原生排盘 |
| lunar-javascript | 1.7.7 | MIT | 来源历法处理 |
| tsx | 4.23.15 | MIT | 常驻服务和测试运行 |
| TypeScript（服务） | 5.9.3 | Apache-2.0 | 服务类型检查 |
| clsx | 2.1.1 | MIT | 来源前端样式组合 |
| Tailwind CSS | 3.4.19 | MIT | 局部来源组件样式生成 |

依赖源码及其完整许可证由各 package-lock.json 锁定的 npm 包提供；使用 `npm ci` 安装后保留原包许可证，二进制或源码再分发时也需要保留其适用声明。原有 React、Framer Motion 等依赖没有为了迁移升级，继续适用原依赖许可证。

## 明确排除

没有复制来源 `docs/tianji-ziwei` 的 CC BY-NC-SA 课程内容，没有复制发布页的数据集，没有把未开源商业断语库或 AI prompt 包含进项目。来源 `db-analysis.ts` 的空占位不等于完整断语内容，本项目不声称拥有或迁移了这些私有内容。代码内保留的出处说明不能被解释为获授课程、图片或外部讲义的额外使用权。
