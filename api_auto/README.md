# 接口自动化项目说明

本项目是一个基于 `Python + pytest` 的接口自动化测试项目，用于业务接口冒烟验证和回归测试。

当前已按业务模块拆分为：

- `user_manage`：用户管理模块，包含登录、用户信息相关接口和用例
- `project_manage`：项目管理模块，包含剧梦项目创建、自由模式项目、自由模式角色相关接口和用例

项目默认环境为 `test`，也支持 `mock` 环境用于本地快速验证框架能力。

## 技术栈

- 测试框架：`pytest`
- HTTP 请求：`requests`
- 配置管理：`PyYAML`、`python-dotenv`
- 测试报告：`allure-pytest`、`pytest-html`
- 扩展能力：`pytest-rerunfailures`、`pytest-xdist`
- 日志工具：`logging` 统一封装

## 目录结构

```text
api_auto/
  AGENTS.md                         项目开发规范，新增/修改用例必须遵循
  README.md                         项目说明
  run_all.py                        一键执行入口
  pytest.ini                        pytest 收集、marker、默认参数配置
  requirements.txt                  Python 依赖

  config/
    config.yaml                     环境、接口路径、鉴权、日志、清理配置
    .env                            本地敏感配置，不提交代码库
    .env.example                    环境变量示例

  data/
    user_manage/
      login_data.yaml               登录接口测试数据
      user_data.yaml                用户接口测试数据
    project_manage/
      project_main_flow_data.yaml   项目主流程测试数据

  src/
    common/
      http_client.py                统一 HTTP 客户端，全项目请求入口
      assert_util.py                通用断言工具
      yaml_util.py                  YAML 和配置读取工具
      logger.py                     日志封装
      sign_util.py                  签名工具预留
    api/
      user_manage/
        login_api.py                登录接口封装
        user_api.py                 用户接口封装
      project_manage/
        project_api.py              项目接口封装

  testcases/
    conftest.py                     全局配置、HTTP、登录鉴权、mock 服务
    user_manage/
      conftest.py                   用户模块专属 fixture
      test_login.py                 登录接口用例
      test_user.py                  用户接口用例
    project_manage/
      conftest.py                   项目模块专属 fixture、数据准备和清理
      test_project_main_flow.py     项目主流程用例

  reports/
    allure-raw/                     Allure 原始结果
    html/report.html                pytest-html 单文件报告

  logs/
    api_auto_YYYYMMDD.log           运行日志
```

## 环境准备

进入项目根目录：

```bash
cd /Users/tuimaogongzhu/Documents/test_api_case/api_auto
```

创建并激活虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

安装依赖：

```bash
pip install -r requirements.txt
```

准备本地环境变量：

```bash
cp config/.env.example config/.env
```

按实际环境修改 `config/.env`：

```env
API_USERNAME=demo_user
API_PASSWORD=demo_password
API_MOBILE=18800000000
API_VERIFY_CODE=999999
API_SECRET=demo_secret
API_TOKEN=
```

## 环境配置

环境入口在 `config/config.yaml`：

- `env`：默认运行环境，目前为 `test`
- `environments.mock`：本地 mock 环境
- `environments.test`：真实测试环境
- `accounts.default`：默认测试账号，从 `.env` 或系统环境变量读取
- `auth`：鉴权请求头配置
- `api_path`：所有业务接口路径
- `cleanup`：测试数据清理开关
- `login`：登录链路配置
- `logging`：日志配置

真实测试环境当前配置为：

```yaml
test:
  base_url: https://112.27.96.227:8182
  timeout: 30
  verify_ssl: false
```

## 运行用例

推荐使用项目入口运行：

```bash
.venv/bin/python run_all.py --env test
```

`run_all.py` 会自动：

- 执行 `testcases/` 下全部用例
- 生成 Allure 原始结果到 `reports/allure-raw/`
- 每次运行前通过 `--clean-alluredir` 清空旧 Allure 原始结果
- 生成 HTML 报告到 `reports/html/report.html`
- 如果安装了 `pytest-rerunfailures`，失败用例默认重跑 1 次

运行 mock 环境：

```bash
.venv/bin/python run_all.py --env mock
```

直接使用 pytest：

```bash
.venv/bin/python -m pytest --env test
```

只跑冒烟用例：

```bash
.venv/bin/python -m pytest --env test -m smoke
```

只跑项目管理模块：

```bash
.venv/bin/python -m pytest --env test testcases/project_manage
```

只跑用户管理模块：

```bash
.venv/bin/python -m pytest --env mock testcases/user_manage
```

## 查看报告

HTML 报告：

```bash
open reports/html/report.html
```

Allure 报告：

```bash
allure serve reports/allure-raw
```

如果本地没有安装 Allure 命令行，可先安装 Allure CLI；`allure-pytest` 只负责生成原始结果，不提供 `allure` 命令。

## 日志

运行日志自动写入 `logs/`：

```text
logs/api_auto_YYYYMMDD.log
```

请求和响应会由 `src/common/http_client.py` 统一记录，并自动脱敏常见敏感字段，例如 token、password。

## 测试数据闭环

项目管理模块已封装数据准备和自动清理：

- `drama_project_data`：准备剧本模式项目创建数据，用例结束后删除项目
- `free_project_data`：准备自由模式项目创建数据，用例结束后删除项目
- `free_project_role_data`：先创建自由模式项目，再创建角色，用例结束后删除项目

用户管理模块已封装用户资料恢复：

- `user_profile_data_guard`：保存用户资料快照，用例结束后恢复修改前数据

清理行为由 `config/config.yaml` 控制：

```yaml
cleanup:
  enabled: true
  fail_on_error: true
```

`fail_on_error: true` 表示清理失败会让用例失败，避免测试环境残留脏数据。

## 开发规范

新增或修改代码前先阅读 `AGENTS.md`。

核心约束：

- 所有请求必须通过 `src/common/http_client.py` 中的全局 `http` 单例发送
- 接口路径必须从 `config/config.yaml` 的 `api_path` 读取
- 业务接口只放在 `src/api/<模块名>/`，只封装请求，不写断言
- 测试用例只放在 `testcases/<模块名>/`
- 测试数据只放在 `data/<模块名>/`
- 登录态统一通过 `testcases/conftest.py` 中的 `auth_headers` fixture 注入
- 模块专属 fixture 放在对应模块的 `conftest.py`
- 用例断言按三层顺序编写：HTTP 状态码、业务 code、核心业务字段
- 核心主流程用例添加 `@pytest.mark.smoke`
- 用例描述、注释、日志统一使用中文

## 新增接口自动化用例流程

1. 在 `config/config.yaml` 的 `api_path` 中新增接口路径。
2. 在 `src/api/<模块名>/xxx_api.py` 中新增接口方法。
3. 在 `data/<模块名>/xxx_data.yaml` 中维护入参和预期结果。
4. 如需数据准备或清理，在 `testcases/<模块名>/conftest.py` 中新增 fixture。
5. 在 `testcases/<模块名>/test_xxx.py` 中编写用例和三层断言。
6. 使用 `mock` 或 `test` 环境验证。

## 当前用例覆盖

用户管理模块：

- 登录成功
- 登录参数校验
- 登录业务异常
- 获取当前用户
- 修改当前用户资料
- 无效 token 鉴权校验

项目管理模块：

- 创建剧本模式项目并查询详情
- 创建自由模式项目并查询详情
- 自由模式项目新增角色并查询角色列表

当前项目管理模块暂未提供修改项目接口，因此 P0 主流程闭环按“创建 -> 查询 -> fixture 删除清理”实现。

## 常见问题

### Allure 里为什么同一个用例既有失败又有成功？

通常是旧的 `reports/allure-raw/` 结果没有清理。当前 `run_all.py` 已加入 `--clean-alluredir`，使用入口命令运行会自动清理旧结果。

如果直接使用 pytest，也可以手动清理：

```bash
find reports/allure-raw -type f ! -name '.gitkeep' -delete
```

### 真实环境用例为什么会跳过部分用户用例？

`test_user.py` 标记了 `mock_only`。这些用户接口是 mock 示例接口，真实测试环境下会自动跳过，避免请求不存在的示例接口。

### 测试环境 HTTPS 证书报错怎么办？

当前 `config/config.yaml` 中 `test.verify_ssl` 已配置为 `false`，用于兼容 IP + HTTPS 的测试环境证书。

### 如何只调试一个用例？

示例：

```bash
.venv/bin/python -m pytest --env test testcases/project_manage/test_project_main_flow.py::TestProjectMainFlow::test_create_free_project_main_flow -q
```
