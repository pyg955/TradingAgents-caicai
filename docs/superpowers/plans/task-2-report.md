# Task 2 报告：替换全局品牌元数据为 CaiCaiAgents

- **Commit:** `f270bc2` — `feat(brand): replace global brand metadata with CaiCaiAgents`
- **分支:** master
- **日期:** 2026-07-20
- **状态:** DONE

## 目标

将全局可见的品牌元数据从 `TradingAgents-CN` 替换为 `CaiCaiAgents`，覆盖浏览器标题、SEO 元数据、PWA 配置、运行时欢迎语、路由标题后缀和仪表盘品牌文本。

## 修改的文件清单与关键变更

### 1. `frontend/index.html`
- `<title>`: `TradingAgents-CN - 多智能体股票分析学习平台` → `CaiCaiAgents - 多智能体股票分析平台`
- `<meta name="keywords">`: 关键词 `TradingAgents` → `CaiCaiAgents`
- `<meta name="author">`: `TradingAgents-CN Team` → `CaiCaiAgents Team`
- `<meta name="description">`、og:description、twitter:description: `多智能体股票分析学习平台` → `多智能体股票分析平台`
- `og:title`、`twitter:title`: 替换为 `CaiCaiAgents - 多智能体股票分析平台`
- `apple-mobile-web-app-title`: `TradingAgents-CN` → `CaiCaiAgents`
- **移除** `og:url` 与 `twitter:url`（原值为旧项目域名 `https://tradingagents.cn/`，按约束不声明旧项目域名）

### 2. `frontend/public/manifest.json`
- `name`: `TradingAgents-CN` → `CaiCaiAgents`
- `short_name`: `TradingAgents` → `CaiCaiAgents`
- `description`: `多智能体股票分析学习平台` → `多智能体股票分析平台`

### 3. `frontend/package.json`
- `name`: `tradingagents-frontend` → `caicaiagents`（小写，符合 npm 包名规范）
- `description`: `TradingAgents-CN 现代化前端界面` → `CaiCaiAgents 多智能体股票分析平台前端界面`

### 4. `frontend/src/router/index.ts`
- 路由标题后缀: `document.title = \`${title} - TradingAgents-CN\`` → `CaiCaiAgents`

### 5. `frontend/src/stores/app.ts`
- 默认应用名（`currentPageTitle` getter 兜底值）: `'TradingAgents-CN'` → `'CaiCaiAgents'`

### 6. `frontend/src/main.ts`
- 开发环境初始化提示: `🚀 TradingAgents-CN v1.0.0-preview 前端应用已启动` → `🚀 CaiCaiAgents v1.0.0-preview 前端应用已启动`

### 7. `frontend/src/App.vue`
- 配置向导完成欢迎语: `配置完成！欢迎使用 TradingAgents-CN` → `配置完成！欢迎使用 CaiCaiAgents`

### 8. `frontend/src/components/ConfigWizard.vue`
- 配置向导欢迎标题: `欢迎使用 TradingAgents-CN` → `欢迎使用 CaiCaiAgents`
- **保留** `placeholder="tradingagents"`（line 70）和默认值 `database: 'tradingagents'`（line 377）—— 这是 MongoDB 数据库名称技术标识符，需与后端配置匹配，按约束保留不动

### 9. `frontend/src/views/Dashboard/index.vue`
- 仪表盘欢迎标题: `欢迎使用 TradingAgents-CN` → `欢迎使用 CaiCaiAgents`

## 验证命令与输出

### 验证 1: 搜索 `TradingAgents-CN`（任务要求的验证命令）

```powershell
Select-String -Path 'frontend/index.html','frontend/package.json','frontend/public/manifest.json','frontend/src/App.vue','frontend/src/main.ts','frontend/src/router/index.ts','frontend/src/stores/app.ts','frontend/src/components/ConfigWizard.vue','frontend/src/views/Dashboard/index.vue' -Pattern 'TradingAgents-CN'
```

**输出:** 空（无匹配结果，退出码 0）。

**结论:** 通过。

### 验证 2: 扩展搜索 `TradingAgents`、`tradingagents.cn`、`Trading Agents`

```powershell
Select-String -Path 'frontend/index.html','frontend/package.json','frontend/public/manifest.json','frontend/src/App.vue','frontend/src/main.ts','frontend/src/router/index.ts','frontend/src/stores/app.ts','frontend/src/components/ConfigWizard.vue','frontend/src/views/Dashboard/index.vue' -Pattern 'TradingAgents|tradingagents\.cn|Trading Agents'
```

**输出:**
```
frontend\src\components\ConfigWizard.vue:70:                placeholder="tradingagents"
frontend\src\components\ConfigWizard.vue:377:    database: 'tradingagents'
```

**结论:** 通过。剩余 2 处均为 MongoDB 数据库名称（技术标识符，与后端 `.env` / Python 配置匹配），不是用户可见品牌文本，按任务约束保留。

## Git 提交

```
[master f270bc2] feat(brand): replace global brand metadata with CaiCaiAgents
 9 files changed, 21 insertions(+), 23 deletions(-)
```

变更统计：
- 9 个文件被修改
- 21 行新增，23 行删除（差值为 -2 行，来自 index.html 移除了 `og:url` 和 `twitter:url` 两行）

## 自审发现

### 已处理项
1. ✅ 所有用户可见的 `TradingAgents-CN` 品牌文本已替换为 `CaiCaiAgents`
2. ✅ index.html 中的旧项目域名 `https://tradingagents.cn/` 已移除（不再声明）
3. ✅ PWA manifest 的 `name` 和 `short_name` 均使用 `CaiCaiAgents`
4. ✅ 路由标题后缀、默认应用名、初始化提示、配置欢迎语、仪表盘品牌已统一为 `CaiCaiAgents`
5. ✅ package.json `name` 已改为小写 `caicaiagents`（符合 npm 包名规范）
6. ✅ 副标题/描述统一为"多智能体股票分析平台"（移除了"学习"二字，与新品牌定位一致）

### 保留的技术标识符（非品牌文本）
1. `frontend/src/components/ConfigWizard.vue:70` — `placeholder="tradingagents"`：MongoDB 数据库名称占位符
2. `frontend/src/components/ConfigWizard.vue:377` — `database: 'tradingagents'`：MongoDB 默认数据库名称

这些与后端实际 MongoDB 数据库名匹配，修改会导致数据库连接失败，按任务约束"不修改后端逻辑"和"技术标识符保留不动"保留原样。

### 潜在问题与后续任务
1. **未运行生产构建验证**：本任务（Task 2）范围仅限品牌元数据替换，构建验证属于 Task 4 范围。本任务未运行 `npm run build`。
2. **其他前端文件可能仍含旧品牌**：本任务范围仅限 plan Task 2 列出的 9 个文件。`BasicLayout.vue`、`AppFooter.vue`、`Login.vue`、`About/index.vue` 等文件的品牌替换属于 Task 3 范围，本任务未触及。
3. **`og:url`/`twitter:url` 移除影响**：移除 OG URL 后，社交平台抓取时将使用页面实际 URL 作为 canonical URL，对功能无影响。

## 测试摘要

- 静态搜索验证: ✅ 通过（`TradingAgents-CN` 在指定文件中无匹配）
- 扩展搜索验证: ✅ 通过（仅剩技术标识符 `tradingagents` 数据库名，按约束保留）
- Git 提交: ✅ 成功（commit `f270bc2`，9 文件变更）
- 生产构建: ⏸ 未运行（属于 Task 4 范围）
- 运行时验证: ⏸ 未运行（属于 Task 4 范围）

## Concerns

无重大 concerns。剩余的 `tradingagents` 数据库名技术标识符按约束保留，符合任务规范。后续 Task 3 将处理其他前端组件（导航、登录、页脚、关于页）的品牌替换，Task 4 将执行构建与运行时验证。
