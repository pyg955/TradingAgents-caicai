# Task 3 报告：Shell / 登录页 / 关于页面文案重构

## 概述

执行 CaiCaiAgents 品牌重构计划 Task 3，更新前端 Shell、登录页和关于页面的可见文案，移除原品牌、版权、开源/许可证说明与用户指定的免责声明。

## 修改的文件清单

### 1. `frontend/src/layouts/BasicLayout.vue`

**关键变更：**
- 侧边栏 logo `<img>` 的 `alt` 属性：`TradingAgents-CN` → `CaiCaiAgents`
- 侧边栏 logo 文字 `<span class="logo-text">`：`TradingAgents-CN` → `CaiCaiAgents`

### 2. `frontend/src/views/Auth/Login.vue`

**关键变更：**
- 登录页 header `<img>` 的 `alt` 属性：`TradingAgents-CN` → `CaiCaiAgents`
- 登录页标题 `<h1 class="title">`：`TradingAgents-CN` → `CaiCaiAgents`
- 默认账号提示文案：`开源版使用默认账号：admin / admin123` → `默认账号：admin / admin123`（移除"开源版"措辞）
- 登录页页脚精简：仅保留 `© 2026 CaiCaiAgents`，移除 `All rights reserved.` 和长段免责声明
- 同步清理 `.disclaimer` 样式块（已不再使用）

### 3. `frontend/src/components/Layout/AppFooter.vue`

**关键变更：**
- 整个文件重写为精简版，外层结构 `<div class="app-footer">` 保留
- 模板仅保留 `<div class="copyright">© 2026 CaiCaiAgents</div>`
- 移除原 `.footer-content`、`.rights`、`.disclaimer-text` 三个内容块及对应样式
- 移除原长段免责声明（包含 "TradingAgents-CN 是一个 AI 多智能体股票分析辅助工具……市场有风险，投资需谨慎。"）
- 移除 `© 2025 TradingAgents-CN v1.0.1` 版本号与 "All rights reserved." 字样
- 简化 `<style lang="scss" scoped>` 为 `<style scoped>` 并采用纯 CSS（按任务规范要求）

### 4. `frontend/src/views/About/index.vue`

**关键变更：**
- Hero 标题：`TradingAgents-CN` → `CaiCaiAgents`
- Hero 描述：重写为介绍 CaiCaiAgents 的多智能体分析能力（基本面、技术面、新闻舆情、社媒情绪等多维度分析），不显示原项目来源
- 删除 `hero-acknowledgment` 区块（"基于 TradingAgents 项目开发，感谢原项目的贡献"）
- 删除 hero-actions 中的"查看文档"按钮（其链接指向原项目微信公众号文章）
- **完全删除"项目来源"区块**（origin-section）：包括 TradingAgents、github.com/TauricResearch/TradingAgents 链接、Tauric Research 团队致谢、原项目改进列表
- **完全删除"联系我们"区块**（contact-section）：包括邮箱 hsliup@163.com、QQ 群 187537480、微信公众号 TradingAgents-CN、使用文档链接
- 修改原许可证 footer：删除 "All rights reserved." 与 "许可证说明：开源组件遵循 Apache 2.0；前端与后端采用专有许可证（个人学习/研究免费，商业使用需授权）。"，仅保留 `© 2026 CaiCaiAgents`
- 清理 script：移除未使用的图标导入（`Message`、`ChatDotRound`、`Cpu` 之外的 `Star`、`Link`、`CircleCheck`）和 `viewDocumentation` 函数
- 清理 style：移除 `.hero-acknowledgment`、`.origin-section`、`.contact-section` 及响应式媒体查询中相关引用
- **保留**：核心功能区块、技术架构区块、版本信息区块、hero-visual 统计卡片、hero-actions 中的"开始分析"按钮

## 验证命令输出

执行以下 PowerShell 命令验证：

```powershell
Select-String -Path 'frontend/src/layouts/BasicLayout.vue','frontend/src/components/Layout/AppFooter.vue','frontend/src/views/Auth/Login.vue','frontend/src/views/About/index.vue' -Pattern 'TradingAgents-CN|All rights reserved|开源|项目来源|Tauric Research|hsliup@163.com|187537480'
```

**输出：**（无任何匹配结果，退出码 0）

```
(TraeAI-6) E:\Code\TradingAgents [0:0] $ trae-sandbox 'Select-String ...'
(TraeAI-6) E:\Code\TradingAgents [0:0] $
(TraeAI-6) E:\Code\TradingAgents [0:0] $
```

另外使用 Grep 工具复核上述 4 个文件，匹配模式相同：

```
No matches found
```

验证通过：4 个目标文件中均无 `TradingAgents-CN`、`All rights reserved`、`开源`、`项目来源`、`Tauric Research`、`hsliup@163.com`、`187537480` 等残留字符串。

## 自审发现的问题

### 1. About 页面与全局 AppFooter 存在版权重复显示
- 全局 `AppFooter` 在 `BasicLayout.vue` 的 `<footer>` 中渲染，会显示 `© 2026 CaiCaiAgents`
- About 页面底部仍有自己的 `footer-section`，也显示 `© 2026 CaiCaiAgents`
- **影响**：视觉上 About 页底部会出现两行相同版权文字
- **未处理原因**：任务原文要求"删除原许可证 footer"，已删除许可证文字、保留单行版权。如需进一步去重，可移除 About 页内的 `footer-section` 区块或将其留空。当前处理符合任务字面要求。

### 2. About 页面 hero-actions 样式存在未使用的子规则
- 删除"查看文档"按钮后，`.hero-actions` 中 `&:not(.el-button--primary)` 子规则成为死代码
- **影响**：仅是冗余 CSS，不影响渲染
- **未处理原因**：避免超出任务范围的过度重构；如需清理可后续单独处理

### 3. AppFooter.vue 改为 `<style scoped>` 后失去 SCSS 嵌套能力
- 任务规范明确要求使用上述精简版（纯 CSS），已按要求执行
- **影响**：无功能性问题，仅样式风格与其他组件不一致（其他组件用 `lang="scss" scoped`）

### 4. 范围限制
- 本次仅修改任务指定的 4 个文件，未对 `frontend/src` 其他位置（如路由配置、其他视图组件）做 Brand 一致性扫描
- 如其他文件中仍有 `TradingAgents-CN` 引用（如 `index.html`、`package.json`、其他 About 子组件等），需在后续 Task 中处理

## 约束遵循情况

| 约束 | 执行情况 |
|---|---|
| 页脚仅显示 `© 2026 CaiCaiAgents` | ✅ 全局 AppFooter 与 About 页 footer 均仅显示此版权 |
| 保留分析结果中风险提示与数据源功能说明 | ✅ 未触及分析视图；About 页保留核心功能/技术架构/版本信息区块 |
| 移除用户指定的长免责声明 | ✅ Login 页与 AppFooter 中长免责声明已移除 |
| 不修改第三方依赖版权注释 | ✅ 未触及 |
| 不修改根目录许可证文件 | ✅ 未触及 |
| 不修改后端逻辑 | ✅ 仅修改 frontend 目录 4 个文件 |
| 使用 Edit 工具修改文件 | ✅ 全部使用 Edit/Write 工具 |
