# 登录页（截图）Pytest 自动化用例（Playwright）

## 1) 安装依赖

```bash
pip install -r requirements-dev.txt
python -m playwright install
```

## 2) 运行

```bash
pytest --base-url http://localhost:8080 --login-path /login
```

生成 HTML 报告（默认输出到 `reports\report.html`）：

```bash
pytest --base-url http://localhost:8080 --login-path /login --html=reports/report.html --self-contained-html
```

生成 Allure 报告（更适合 UI 自动化排障）：

```bash
pytest --base-url http://localhost:8080 --login-path /login --alluredir=reports/allure-results
allure generate reports/allure-results -o reports/allure-report --clean
```

> Allure 需要额外安装 Allure Commandline（系统工具），否则只能产出 `allure-results` 目录。

也可以用环境变量：

```bash
setx LOGIN_BASE_URL "http://localhost:8080"
setx LOGIN_PATH "/login"
pytest
```

## 3) 可选：Stub 登录成功

如果你的登录接口路径可以匹配到（例如 `**/api/auth/login`），设置：

```bash
setx LOGIN_API_PATTERN "**/api/auth/login"
pytest -k success_via_stubbed_api
```

> 说明：由于不同项目的校验文案 / 组件库 / DOM 结构不同，部分断言做了“通用错误提示探测”，必要时请在 `tests/pages/login_page.py` 里调整定位器和预期关键词。
