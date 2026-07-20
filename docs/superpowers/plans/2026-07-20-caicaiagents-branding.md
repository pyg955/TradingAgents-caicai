# CaiCaiAgents Branding Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 TradingAgents-CN 前端可见品牌重构为 CaiCaiAgents，并使用用户提供的图片作为站点图标。

**Architecture:** 仅修改前端静态资源和可见文案，不改动 API、后端、数据库或业务数据流。将附件裁剪为 PNG 资源，并由 HTML、PWA 配置、导航和登录页面共用。

**Tech Stack:** Vue 3、TypeScript、Vite、SCSS、PowerShell、Node.js/npm。

## Global Constraints

- 所有用户可见产品名使用 `CaiCaiAgents`。
- 图标文件固定为 `frontend/public/logo.png`。
- 页脚仅显示 `© 2026 CaiCaiAgents`。
- 保留分析结果中风险提示与数据源功能说明。
- 不修改第三方依赖版权注释、根目录许可证文件或后端逻辑。

---

## File Structure

- Create: `frontend/public/logo.png` — 由用户附件裁剪出的圆角方形应用图标。
- Modify: `frontend/index.html` — 浏览器标题、SEO 元数据、favicon、Apple 图标和 PWA 名称。
- Modify: `frontend/public/manifest.json` — PWA 名称和 PNG 图标。
- Modify: `frontend/public/logo.svg` — 移除旧图标资源，改为不再引用。
- Modify: `frontend/src/layouts/BasicLayout.vue` — 导航 logo 和文字。
- Modify: `frontend/src/views/Auth/Login.vue` — 登录品牌、默认账号提示和页脚。
- Modify: `frontend/src/components/Layout/AppFooter.vue` — 页脚文案。
- Modify: `frontend/src/views/About/index.vue` — 移除项目来源/旧联系方式/许可证区块，替换产品介绍。
- Modify: `frontend/src/components/ConfigWizard.vue`、`frontend/src/views/Dashboard/index.vue`、`frontend/src/App.vue`、`frontend/src/router/index.ts`、`frontend/src/stores/app.ts`、`frontend/src/main.ts` — 可见名称、路由标题和启动提示。
- Modify: `frontend/package.json` — 包描述。

### Task 1: Create Shared Brand Asset

**Files:**
- Create: `frontend/public/logo.png`
- Modify: `frontend/index.html:5,42`
- Modify: `frontend/public/manifest.json:1-15`
- Modify: `frontend/src/layouts/BasicLayout.vue:11-13`
- Modify: `frontend/src/views/Auth/Login.vue:5`

**Interfaces:**
- Consumes: 用户提供的附件图片。
- Produces: 公共 URL `/logo.png`，可由 HTML、PWA 和 Vue `<img>` 使用。

- [ ] **Step 1: 从附件生成应用图标**

运行 PowerShell 图像裁剪脚本，输出 `frontend/public/logo.png`。裁剪区域聚焦黄色书封与封面小狗，缩放为 512×512 PNG。

- [ ] **Step 2: 切换图标引用**

将 HTML favicon、Apple touch icon、PWA manifest 和 Vue `<img>` 的 `/logo.svg` 引用替换为 `/logo.png`；为 manifest 图标设置 `sizes: "512x512"`、`type: "image/png"`。

- [ ] **Step 3: 验证图标文件和引用**

运行：

```powershell
Test-Path frontend/public/logo.png
```

预期：`True`。

运行：

```powershell
Select-String -Path frontend/index.html,frontend/public/manifest.json,frontend/src/layouts/BasicLayout.vue,frontend/src/views/Auth/Login.vue -Pattern '/logo.png'
```

预期：每个使用图标的文件均有匹配。

### Task 2: Replace Global Brand Metadata

**Files:**
- Modify: `frontend/index.html:5-42`
- Modify: `frontend/public/manifest.json:1-15`
- Modify: `frontend/package.json:2-4`
- Modify: `frontend/src/router/index.ts:421`
- Modify: `frontend/src/stores/app.ts:88`
- Modify: `frontend/src/main.ts:146`
- Modify: `frontend/src/App.vue:160`
- Modify: `frontend/src/components/ConfigWizard.vue:27`
- Modify: `frontend/src/views/Dashboard/index.vue:7`

**Interfaces:**
- Consumes: 产品名称 `CaiCaiAgents` 与副标题“多智能体股票分析平台”。
- Produces: 所有浏览器标题、启动欢迎语和 PWA 名称均显示新品牌。

- [ ] **Step 1: 更新静态元数据**

将 `frontend/index.html` 的标题、author、Open Graph、Twitter、Apple web app title 改为 CaiCaiAgents；将域名相关 URL 改为相对产品描述，不声明旧项目域名。将 `manifest.json` 的 `name` 和 `short_name` 改为 CaiCaiAgents。

- [ ] **Step 2: 更新运行时名称**

替换路由标题后缀、默认应用名、初始化提示、配置完成欢迎语、配置向导和仪表盘的品牌文本为 CaiCaiAgents。

- [ ] **Step 3: 搜索验证旧品牌**

运行：

```powershell
Select-String -Path frontend/index.html,frontend/package.json,frontend/public/manifest.json,frontend/src/App.vue,frontend/src/main.ts,frontend/src/router/index.ts,frontend/src/stores/app.ts,frontend/src/components/ConfigWizard.vue,frontend/src/views/Dashboard/index.vue -Pattern 'TradingAgents-CN'
```

预期：无匹配结果。

### Task 3: Update Shell, Login, and About Copy

**Files:**
- Modify: `frontend/src/layouts/BasicLayout.vue:11-13`
- Modify: `frontend/src/components/Layout/AppFooter.vue:1-43`
- Modify: `frontend/src/views/Auth/Login.vue:1-72`
- Modify: `frontend/src/views/About/index.vue:1-460`

**Interfaces:**
- Consumes: `CaiCaiAgents`、页脚文本 `© 2026 CaiCaiAgents`。
- Produces: 导航、登录和关于页面不显示原品牌、原项目来源、开源/许可证说明与用户指定的免责声明。

- [ ] **Step 1: 更新导航和登录页**

将 `BasicLayout.vue` 导航文字和 alt 替换为 CaiCaiAgents，登录页标题与 alt 替换为 CaiCaiAgents，删除“开源版”措辞，保留默认账号信息为“默认账号：admin / admin123”，登录页页脚仅保留 `© 2026 CaiCaiAgents`。

- [ ] **Step 2: 精简全局页脚**

将 `AppFooter.vue` 的内容替换为：

```vue
<div class="copyright">© 2026 CaiCaiAgents</div>
```

同时删除 `.rights` 与 `.disclaimer-text` 样式。

- [ ] **Step 3: 重构关于页面**

将 hero 标题替换为 CaiCaiAgents；删除 `hero-acknowledgment`；删除项目来源区块、联系信息区块与原许可证 footer。保留核心功能、技术架构和版本信息；将 hero 描述改为介绍 CaiCaiAgents 的多智能体分析能力，不显示原项目来源。

- [ ] **Step 4: 搜索验证受限文案**

运行：

```powershell
Select-String -Path frontend/src/layouts/BasicLayout.vue,frontend/src/components/Layout/AppFooter.vue,frontend/src/views/Auth/Login.vue,frontend/src/views/About/index.vue -Pattern 'TradingAgents-CN|All rights reserved|开源|项目来源|Tauric Research|hsliup@163.com|187537480'
```

预期：无匹配结果。

### Task 4: Build and Runtime Verification

**Files:**
- Verify: `frontend/**`

**Interfaces:**
- Consumes: Tasks 1–3 的静态资源与文案。
- Produces: 可构建、可通过本地 Vite 加载的 CaiCaiAgents 前端。

- [ ] **Step 1: 运行生产构建**

运行：

```powershell
npm run build
```

工作目录：`frontend`。预期：退出码 0。

- [ ] **Step 2: 验证本地前端响应**

运行：

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:3000/ | Select-Object StatusCode, Content
```

预期：`StatusCode` 为 `200`，HTML 包含 `CaiCaiAgents`。

- [ ] **Step 3: 最终搜索验证**

运行：

```powershell
Select-String -Path frontend/index.html,frontend/package.json,frontend/public/manifest.json,frontend/src/**/*.vue,frontend/src/**/*.ts -Pattern 'TradingAgents-CN|All rights reserved' -ErrorAction SilentlyContinue
```

预期：无用户可见源文件匹配结果。
