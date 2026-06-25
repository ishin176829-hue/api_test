# 接口自动化项目开发规范

> 本文件是本项目唯一主规范。生成、修改、重构接口自动化代码时，必须优先遵循本文件。

## 一、项目概述

本项目为 `Python + pytest` 接口自动化测试项目，用于业务接口冒烟验证和全量回归。

所有代码生成、用例编写、文件创建、模块拆分必须与现有框架保持统一风格。动手前必须先阅读同模块已有 `*_api.py`、`test_*.py`、`data/*.yaml` 和模块级 `conftest.py`，完全对齐后再写。

## 二、技术栈与依赖

| 类别 | 选型 |
|------|------|
| 测试框架 | pytest |
| HTTP 请求 | requests，经 `src/common/http_client.py` 统一封装 |
| 配置管理 | pyyaml + python-dotenv |
| 测试报告 | allure-pytest + pytest-html |
| 扩展插件 | pytest-rerunfailures、pytest-xdist |
| 日志工具 | logging，经 `src/common/logger.py` 统一封装 |

## 三、目录结构与职责

所有代码按「大业务模块」分层管理，模块下再按接口功能细分文件。新增接口、用例、数据必须放入对应模块目录，禁止在根目录零散创建。

```text
api_auto/
  config/
    config.yaml
    .env
    .env.example

  data/
    user_manage/
      login_data.yaml
      user_data.yaml
    project_manage/
      project_main_flow_data.yaml

  src/
    common/
      http_client.py
      assert_util.py
      yaml_util.py
      logger.py
      sign_util.py
    api/
      user_manage/
        login_api.py
        user_api.py
      project_manage/
        project_api.py

  testcases/
    conftest.py
    user_manage/
      conftest.py
      test_login.py
      test_user.py
    project_manage/
      conftest.py
      test_project_main_flow.py

  reports/
  logs/
  run_all.py
  pytest.ini
  requirements.txt
```

### 目录职责与命名约定

| 目录层级 | 核心职责 | 命名约定 |
|----------|----------|----------|
| `config/` | 环境配置、全局路由、公共参数 | `config.yaml` 为主配置，`.env` 存敏感信息 |
| `data/` | 测试用例数据、参数化数据 | 按业务模块建子目录，数据文件以 `xxx_data.yaml` 命名 |
| `src/common/` | 公共工具类 | 全局通用，不按模块拆分 |
| `src/api/` | 业务接口封装层 | 按业务模块建子目录，接口文件以 `xxx_api.py` 命名 |
| `testcases/` | 测试用例层 | 按业务模块建子目录，用例文件以 `test_xxx.py` 命名，类以 `TestXxx` 开头 |
| `reports/` | 测试报告产物 | 代码中禁止硬写死绝对路径 |
| `logs/` | 运行日志文件 | 自动按天生成，禁止提交到代码库 |

### 强制分层规则

1. 新增接口必须先归属到对应业务模块，再创建文件，禁止直接放在 `src/api/` 根目录。
2. 测试用例、测试数据必须与接口模块一一对应，保持目录结构一致。
3. 模块专属夹具放在 `testcases/<模块名>/conftest.py`，全局夹具保留在 `testcases/conftest.py`。
4. 跨模块复用的公共接口如后续出现，可新增 `src/api/common_api/`，但必须先确认现有模块无法承载。
5. 重构和新增代码时，必须自动修复导入路径，保证可直接运行。
6. `src/common/` 公共工具层保持全局通用，不因业务模块拆分。

## 四、主流程范围定义

### 4.1 默认交付范围

未特别声明时，默认只交付 **P0 主流程**：

- 登录态下的核心业务链路
- 冒烟用例
- 必要的数据准备
- 用例结束后的自动清理
- 可稳定重复执行

P1 查询补充、P2 参数校验、P3 权限/越权/业务异常，只有用户明确要求时再补充。

### 4.2 P0 主流程交付标准

1. 写操作链路优先覆盖核心闭环，例如创建 → 查询 → 修改 → 删除。若当前业务缺少修改接口，可覆盖创建 → 查询 → 删除，并说明原因。
2. 核心主流程用例必须添加 `@pytest.mark.smoke`。
3. 产生落库数据的用例，必须通过 fixture 实现后置清理。
4. 测试数据名称必须带唯一标识，例如时间戳或随机串，避免重名冲突。
5. 断言必须完成三层校验：HTTP 状态码、业务返回码、核心业务字段。

### 4.3 场景覆盖规则

| 接口类型 | 默认最低覆盖 | 是否要求闭环 | 说明 |
|----------|--------------|--------------|------|
| 写操作 | P0 正向主流程 | 必须 | 通过 fixture 清理落库数据 |
| 只读接口 | 正向查询 + 关键字段 | 不要求 | 不得为了闭环硬凑写接口 |
| 参数/边界/异常 | 用户明确要求后补充 | 不要求 | 不阻塞 P0 主流程交付 |

## 五、核心编码强制规范

### 5.1 统一请求封装

- 所有接口请求必须使用 `src/common/http_client.py` 中的 `http` 全局单例。
- 禁止在用例内直接调用 `requests`。
- 禁止重复创建 `Session`。
- 请求路径统一从 `config/config.yaml` 的 `api_path` 中读取，禁止硬编码接口地址。
- API 层方法只返回 `requests.Response`，不做断言。

### 5.2 环境与配置

- 环境切换通过 `--env` 命令行参数实现，支持 `mock` / `test` / `prod`。
- 禁止在用例代码中硬编码域名、账号、密码、token、密钥。
- 敏感信息统一放入 `config/.env` 或系统环境变量，不得写入代码或 yaml 测试数据。
- 真实环境的域名、超时、证书校验配置统一维护在 `config/config.yaml`。

### 5.3 鉴权复用

- 登录态统一通过 `testcases/conftest.py` 中的 `auth_headers` fixture 注入。
- 业务用例禁止重复编写登录代码。
- 业务用例禁止手动拼接 token。
- 跨账号场景可单独封装 fixture，默认全局复用同一个测试账号。

### 5.4 数据驱动

- 多场景用例必须使用 `@pytest.mark.parametrize` 参数化实现。
- 用例入参、预期结果统一存入 `data/<模块名>/` 目录的 yaml 文件。
- 新增场景优先修改数据文件，尽量不改动用例代码。
- 数据文件中只维护业务输入和预期，不放环境域名、账号密码、token。

## 六、测试用例编写标准

### 6.1 三层断言规则

所有用例必须按以下顺序分层断言，禁止只校验业务码跳过状态码：

1. 第一层：HTTP 响应状态码，例如 `resp.status_code == 200`
2. 第二层：业务返回码，例如 `res["code"] == 预期值`
3. 第三层：核心业务字段校验，例如返回数据结构、关键字段值、非空校验

如果真实接口响应结构不是统一字段，例如有的返回 `data`、有的返回 `result.item`，必须按现有接口真实结构和同模块已有代码处理，禁止臆造统一响应结构。

### 6.2 Allure 报告规范

1. 每个用例文件必须添加三级标签：
   - `@allure.feature("模块名")`
   - `@allure.story("接口/功能名")`
   - `@allure.title("用例描述")`
2. 用例内部使用 `with allure.step("步骤描述")` 拆分关键步骤。
3. 请求与响应信息已由 `http_client` 自动挂载到报告，无需重复手动附加。

### 6.3 用例标记规则

- 核心主流程用例必须添加 `@pytest.mark.smoke`。
- 模块标记使用 `@pytest.mark.login`、`@pytest.mark.user`、`@pytest.mark.project` 等已在 `pytest.ini` 注册的 marker。
- 只适合 mock 环境的用例使用 `@pytest.mark.mock_only`。
- 禁用、待调试用例使用 `@pytest.mark.skip` 并说明原因。
- 新增 marker 前必须同步注册到 `pytest.ini`。

## 七、用例闭环与数据清理

1. 所有产生落库数据的用例，必须通过 fixture 实现后置清理，禁止遗留脏数据。
2. 模块级数据准备、数据清理逻辑放在对应模块的 `conftest.py` 中。
3. 不允许在单条用例内硬编码删除逻辑，统一通过 fixture 自动清理。
4. 清理逻辑必须尽量在用例成功、失败、断言失败时都能执行。
5. 清理失败时应暴露错误；当前项目通过 `config/config.yaml` 的 `cleanup.fail_on_error` 控制。
6. 只读接口、异常校验类用例无需强制闭环，不得冗余增加无关接口调用。

## 八、代码风格要求

- 所有代码注释、日志、用例描述统一使用中文。
- 函数、变量使用蛇形命名法 `snake_case`。
- 类名使用大驼峰。
- 关键逻辑必须添加注释说明业务含义。
- 禁止出现魔法数字，常量优先提取到配置或公共变量。
- 保持与同模块已有代码风格一致，不引入不必要的新抽象。

## 九、禁止臆造与待确认规则

当缺少以下信息时，禁止自行猜测并写死实现：

- 接口路径
- 请求方法
- 必填请求字段
- 关键响应字段
- 业务成功码或错误码
- 清理接口或清理字段

处理方式：

1. 先查同模块已有代码、配置、数据和日志。
2. 如果仍无法确认，只生成安全骨架或 TODO。
3. 在回复中列出待确认项。
4. 不得为了让测试“看起来完整”而臆造字段或断言。

## 十、执行与报告约定

全量执行测试环境用例：

```bash
.venv/bin/python run_all.py --env test
```

执行 mock 环境：

```bash
.venv/bin/python run_all.py --env mock
```

只跑冒烟用例：

```bash
.venv/bin/python -m pytest --env test -m smoke
```

查看 HTML 报告：

```bash
open reports/html/report.html
```

查看 Allure 报告：

```bash
allure serve reports/allure-raw
```

`run_all.py` 已配置 `--clean-alluredir`，通过入口运行时会自动清理旧 Allure 原始结果。

## 十一、Codex 执行协议

每次生成或修改 API 自动化代码时，必须遵循：

1. 先阅读同模块已有 `*_api.py`、`test_*.py`、`data/*.yaml`、`conftest.py`。
2. 优先保持现有业务逻辑、断言层级、数据格式和命名风格。
3. 默认只交付 P0 主流程；P1/P2/P3 需用户明确要求。
4. 禁止用例内直接请求、硬编码 URL/账号、跳过 HTTP 状态码断言、手动拼 token。
5. 涉及落库数据必须实现 fixture 自动清理。
6. 修改后必须运行合理范围的测试验证。
7. 最终回复必须包含：变更文件、验证命令与结果、未完成项或待确认项。
