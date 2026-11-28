# Git 初始化 & 首次推送（API 测开项目）

本机若没有 git，先安装：
```powershell
winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
```

## 1. 初始化本地仓库
```powershell
cd C:\Users\Administrator\.cline\data\workspaces\chat\api-sdet
git init -b main
git config user.name  "你的名字"
git config user.email "you@example.com"
```

`.gitignore` 已配置好，会自动忽略 `report/`、`__pycache__/`、`.pytest_cache/` 等。

## 2. 添加并提交
```powershell
git add .
git commit -m "API 测开框架：pytest+requests+JWT+Allure+CI"
```

## 3. 在 GitHub 建远程仓库
- 到 github.com 新建空仓库（不要勾选自动生成 README/.gitignore，避免冲突）
- 复制仓库地址，例如 `https://github.com/<用户名>/api-sdet.git`

## 4. 关联远程并推送
```powershell
git remote add origin https://github.com/<用户名>/api-sdet.git
git push -u origin main
```

## 5. 开启 GitHub Pages（展示 Allure 报告）
仓库 **Settings → Pages → Source 选「GitHub Actions」**
之后每次 push 到 main，CI（`.github/workflows/ci.yml`）会自动：
- 跑全部 24 条接口用例
- 生成 Allure 报告并发布到 Pages，地址形如
  `https://<用户名>.github.io/api-sdet/`

## 日常用法
```powershell
git add . && git commit -m "改动说明" && git push
```
