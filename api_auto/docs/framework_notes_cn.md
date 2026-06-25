# 接口自动化框架中文注释版说明

这份文档用更容易理解的方式解释整个框架。你可以先看这份文档，再去看每个源码文件里的中文注释。

## 一、框架分层思想

这个框架把接口自动化拆成四层：

```text
测试用例层 testcases/
    负责描述“测什么”和“怎么断言结果”

业务接口层 src/api/
    负责描述“某个业务接口怎么调用”

公共工具层 src/common/
    负责提供通用能力，例如 HTTP 请求、日志、断言、读配置、签名

配置与数据层 config/ 和 data/
    负责放环境地址、账号变量、测试数据
```

这样做的好处是：接口路径变了，优先改 `config/`；请求参数变了，优先改 `src/api/`；测试数据变了，优先改 `data/`；测试判断标准变了，优先改 `testcases/`。

## 二、一次测试运行的大概流程

当你执行：

```bash
python run_all.py
```

框架会做这些事：

1. `run_all.py` 调用 pytest。
2. pytest 读取 `pytest.ini`，知道测试用例在 `testcases/` 目录。
3. pytest 加载 `testcases/conftest.py`，准备全局夹具。
4. `conftest.py` 读取 `config/config.yaml` 和 `config/.env`。
5. 如果环境是 `mock`，就用 `MockTransport` 模拟后端返回。
6. 测试用例调用 `src/api/` 里的业务接口类。
7. 业务接口类调用 `src/common/http_client.py` 统一发请求。
8. 测试用例用 `src/common/assert_util.py` 做断言。
9. 运行过程写入 `logs/`，报告写入 `reports/`。
10. 会产生数据的用例通过夹具做准备和清理，保证成功失败都尽量恢复现场。

## 三、为什么要有业务接口层

测试用例里不要直接写：

```python
requests.post("https://xxx/api/login", json={...})
```

而是写：

```python
login_api.login(username, password)
```

这样测试用例会更像业务语言，也更容易维护。以后登录接口路径、请求字段、鉴权方式变化时，只需要改 `src/api/login_api.py`，不需要到处找所有测试用例。

## 四、为什么要有公共 HTTP 客户端

所有接口请求都会经过 `HttpClient`。它统一处理这些事情：

- 拼接完整 URL
- 设置超时时间
- 设置 SSL 校验
- 打印请求日志
- 打印响应日志
- 对密码、token、密钥做日志脱敏
- 支持真实请求，也支持 mock 请求

这就避免了每个用例里重复写请求逻辑。

## 五、为什么要做数据驱动

比如登录测试可能有很多数据：

- 正确账号密码
- 密码为空
- 账号不存在
- 密码错误

这些数据适合放到 `data/user_manage/login_data.yaml`。测试代码只写一份，pytest 会根据数据自动跑多遍。

## 六、接入真实项目的建议顺序

1. 先在 `config/config.yaml` 配好测试环境地址和接口路径。
2. 在 `config/.env` 填真实测试账号密码。
3. 在 `src/api/` 新增或修改业务接口类。
4. 在 `data/` 准备测试数据。
5. 在 `testcases/` 写主流程测试。
6. 先只跑 smoke 用例，稳定后再扩展 regression 用例。

## 七、常用命令

```bash
# 进入项目
cd api_auto

# 激活虚拟环境
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 运行全部用例
python run_all.py

# 运行冒烟用例
pytest -m smoke

# 指定环境运行
pytest --env test
```

## 八、你以后最常改的文件

- `config/config.yaml`：改环境地址、接口路径。
- `config/.env`：改账号、密码、密钥。
- `data/*.yaml` 和 `data/*.csv`：改测试数据。
- `src/api/*.py`：封装业务接口。
- `testcases/test_*.py`：编写测试用例和断言。

## 九、一条业务测试用例跑通的详细流程

下面以“登录成功用例”和“获取当前用户信息用例”为例，梳理一次自动化测试从启动到结束的完整过程。你可以把它理解成 pytest 在背后帮我们串起来的一条流水线。

### 1. 启动测试入口

你执行命令：

```bash
python run_all.py
```

首先进入文件：

```text
run_all.py
```

这个文件会做几件事：

1. 准备 pytest 运行参数：`args = ["-s", "testcases"]`。
2. 检查是否安装了 `allure-pytest`。
3. 如果安装了，就追加报告参数：`--alluredir=reports/allure-raw`。
4. 检查是否安装了 `pytest-html`。
5. 如果安装了，就追加 HTML 报告参数：`--html=reports/html/report.html`。
6. 最后调用 `pytest.main(args)`，正式交给 pytest 执行测试。

涉及文件：

```text
run_all.py
reports/allure-raw/
reports/html/
```

### 2. pytest 读取全局配置

pytest 启动后，会先读取：

```text
pytest.ini
```

这个文件告诉 pytest：

1. 测试用例目录是 `testcases`。
2. Python 导入路径包含当前目录，所以代码里可以写 `from src.common.xxx import xxx`。
3. 默认运行参数包含 `-q --strict-markers --disable-warnings`。
4. 当前框架有哪些标签，例如 `smoke`、`regression`、`login`、`user`。

涉及文件：

```text
pytest.ini
testcases/
```

### 3. pytest 加载全局夹具

pytest 在收集测试用例前，会自动加载：

```text
testcases/conftest.py
```

`conftest.py` 是 pytest 的全局夹具文件，里面定义了很多测试用例可以直接使用的对象，例如：

- `config`
- `logger`
- `http_client`
- `login_api`
- `user_api`
- `auth_headers`

这些对象不用在测试用例里手动创建，pytest 会在用例需要时自动准备好。

涉及文件：

```text
testcases/conftest.py
```

### 4. 加载环境配置

当某个 fixture 或测试用例需要 `config` 时，会执行：

```python
config(pytestconfig)
```

位置在：

```text
testcases/conftest.py
```

它内部会调用：

```python
load_config(pytestconfig.getoption("--env"))
```

`load_config` 的位置在：

```text
src/common/yaml_util.py
```

这里会继续读取：

```text
config/config.yaml
```

如果你执行命令时传了：

```bash
pytest --env test
```

那么本次环境就是 `test`。

如果没有传 `--env`，框架会继续看系统环境变量 `RUN_ENV`。

如果 `RUN_ENV` 也没有设置，就使用 `config/config.yaml` 里的默认值：

```yaml
env: mock
```

涉及文件：

```text
testcases/conftest.py
src/common/yaml_util.py
config/config.yaml
```

### 5. 加载本地隐私配置

读取 YAML 配置时，`src/common/yaml_util.py` 会先调用：

```python
_load_local_env()
```

它会读取：

```text
config/.env
```

这个文件里放账号、密码、密钥等隐私信息，例如：

```text
API_USERNAME=demo_user
API_PASSWORD=demo_password
API_SECRET=demo_secret
```

然后 `resolve_env_vars` 会把配置或测试数据中的占位符替换成真实值。

比如 `config/config.yaml` 里写的是：

```yaml
username: ${API_USERNAME}
password: ${API_PASSWORD}
```

最终会变成：

```yaml
username: demo_user
password: demo_password
```

涉及文件：

```text
src/common/yaml_util.py
config/.env
config/config.yaml
```

### 6. 创建日志对象

当测试需要 `logger` fixture 时，会执行：

```python
logger(config)
```

位置在：

```text
testcases/conftest.py
```

它会调用：

```python
setup_logger(...)
```

`setup_logger` 的位置在：

```text
src/common/logger.py
```

日志配置来自：

```text
config/config.yaml
```

例如：

```yaml
logging:
  level: INFO
  file_name: api_auto_{date}.log
```

最终日志会写到：

```text
logs/api_auto_YYYYMMDD.log
```

涉及文件：

```text
testcases/conftest.py
src/common/logger.py
config/config.yaml
logs/api_auto_YYYYMMDD.log
```

### 7. 创建统一 HTTP 客户端

当测试需要 `http_client` fixture 时，会执行：

```python
http_client(config, logger)
```

位置在：

```text
testcases/conftest.py
```

这里会判断当前环境：

```python
if config["env"] == "mock":
    transport = MockTransport(...)
```

如果当前是 `mock` 环境，就不会真的请求网络，而是使用 `MockTransport` 模拟接口返回。

如果当前是 `test` 或其他真实环境，就不会传 `MockTransport`，后续会通过 `requests` 发送真实 HTTP 请求。

最后会配置全局 HTTP 单例：

```python
http.configure(...)
```

`HttpClient` 的位置在：

```text
src/common/http_client.py
```

涉及文件：

```text
testcases/conftest.py
src/common/http_client.py
config/config.yaml
```

### 8. 创建业务接口对象

测试用例不会直接调用 `HttpClient`，而是调用业务接口对象。

例如登录用例需要：

```python
login_api
```

pytest 会执行：

```python
login_api(http_client, config)
```

位置在：

```text
testcases/conftest.py
```

然后创建：

```python
LoginAPI(config["api_path"])
```

`LoginAPI` 的位置在：

```text
src/api/login_api.py
```

用户接口同理，会创建：

```python
UserAPI(config["api_path"])
```

`UserAPI` 的位置在：

```text
src/api/user_api.py
```

接口路径来自：

```text
config/config.yaml
```

例如：

```yaml
api_path:
  login: /api/login
  logout: /api/logout
  current_user: /api/users/me
```

涉及文件：

```text
testcases/conftest.py
src/api/login_api.py
src/api/user_api.py
config/config.yaml
```

### 9. pytest 收集测试用例

pytest 会到 `testcases/` 目录下寻找测试文件。

当前框架里主要有：

```text
testcases/user_manage/test_login.py
testcases/user_manage/test_user.py
```

pytest 会识别：

```python
def test_login(...)
def test_get_current_user(...)
def test_update_current_user_profile(...)
```

因为这些函数名都以 `test_` 开头。

涉及文件：

```text
testcases/user_manage/test_login.py
testcases/user_manage/test_user.py
```

### 10. 读取测试数据

以登录用例为例，`testcases/user_manage/test_login.py` 中有：

```python
@pytest.mark.parametrize("case", load_login_cases(), ids=lambda case: case["name"])
```

这表示 pytest 收集用例时，会先执行：

```python
load_login_cases()
```

它会读取：

```text
data/user_manage/login_data.yaml
```

然后取出里面的：

```yaml
cases:
```

每一条 case 都会变成一次独立执行。

当前登录数据包括：

```text
login_success
login_missing_password
```

用户资料修改用例类似，它在 `testcases/user_manage/test_user.py` 中调用：

```python
load_user_cases()
```

读取：

```text
data/user_manage/user_data.yaml
```

YAML 中每一条测试数据都会变成一次独立执行。

涉及文件：

```text
testcases/user_manage/test_login.py
data/user_manage/login_data.yaml
testcases/user_manage/test_user.py
data/user_manage/user_data.yaml
src/common/yaml_util.py
```

### 11. 执行登录成功用例

以 `login_success` 这条数据为例，pytest 开始执行：

```python
test_login(login_api, case)
```

位置在：

```text
testcases/user_manage/test_login.py
```

这里的 `case` 来自：

```text
data/user_manage/login_data.yaml
```

内容大概是：

```yaml
name: login_success
username: ${API_USERNAME}
password: ${API_PASSWORD}
expected:
  status_code: 200
  code: 0
  message: success
  token_required: true
```

经过环境变量替换后，username 和 password 会变成 `.env` 里的真实账号密码。

涉及文件：

```text
testcases/user_manage/test_login.py
data/user_manage/login_data.yaml
config/.env
```

### 12. 测试用例调用业务接口层

登录测试中会执行：

```python
response = login_api.login(case["username"], case["password"])
```

`login_api.login` 的位置在：

```text
src/api/login_api.py
```

它会组装请求体：

```python
payload = {"username": username, "password": password}
```

然后调用统一 HTTP 客户端：

```python
return self.client.post(self.paths["login"], json=payload)
```

这里的 `self.paths["login"]` 来自：

```text
config/config.yaml
```

也就是：

```text
/api/login
```

涉及文件：

```text
testcases/user_manage/test_login.py
src/api/login_api.py
config/config.yaml
```

### 13. 统一 HTTP 客户端发送请求

业务接口层调用：

```python
self.client.post(...)
```

会进入：

```text
src/common/http_client.py
```

执行流程是：

1. `post()` 调用 `request("POST", path, **kwargs)`。
2. `_build_url(path)` 拼出完整 URL。
3. `_log_request(...)` 打印请求日志。
4. 如果是 mock 环境，调用 `MockTransport`。
5. 如果是真实环境，调用 `requests.Session.request(...)`。
6. `_log_response(...)` 打印响应日志。
7. 返回 `response` 给业务接口层。
8. 业务接口层再把 `response` 返回给测试用例。

mock 环境下，URL 会类似：

```text
mock://local/api/login
```

真实 test 环境下，URL 会类似：

```text
https://test-api.example.com/api/login
```

涉及文件：

```text
src/common/http_client.py
testcases/conftest.py
logs/api_auto_YYYYMMDD.log
```

### 14. mock 环境下模拟后端返回

如果当前环境是 `mock`，请求不会出本机，而是进入：

```text
testcases/conftest.py
```

里面的：

```python
class MockTransport
```

登录请求会进入：

```python
_login(url, body)
```

它会判断：

1. 账号或密码为空，返回 400。
2. 账号密码不正确，返回 401。
3. 账号密码正确，返回 200，并带上 token。

登录成功时返回内容类似：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "token": "mock-token",
    "user_id": 10001
  }
}
```

涉及文件：

```text
testcases/conftest.py
src/common/http_client.py
```

### 15. 测试用例进行断言

接口返回后，测试用例继续执行断言。

位置在：

```text
testcases/user_manage/test_login.py
```

代码逻辑是：

```python
assert_status_code(response, expected["status_code"])
assert_json_value(response, "code", expected["code"])
assert_json_value(response, "message", expected["message"])
```

这些断言函数来自：

```text
src/common/assert_util.py
```

它们会检查：

1. HTTP 状态码是不是预期值。
2. 响应 JSON 里的 `code` 是不是预期值。
3. 响应 JSON 里的 `message` 是不是预期值。
4. 如果当前用例要求必须返回 token，就检查 token 不为空。

涉及文件：

```text
testcases/user_manage/test_login.py
src/common/assert_util.py
```

### 16. 执行需要登录态的用户用例

以获取当前用户信息为例，pytest 执行：

```python
test_get_current_user(user_api, auth_headers)
```

位置在：

```text
testcases/user_manage/test_user.py
```

这里依赖两个 fixture：

```text
user_api
auth_headers
```

`user_api` 前面已经说过，会创建 `UserAPI`。

`auth_headers` 的位置在：

```text
testcases/conftest.py
```

它会先调用登录接口：

```python
response = login_api.login(account["username"], account["password"])
```

登录成功后取出：

```python
response.json()["data"]["token"]
```

然后按 `config.auth` 统一生成鉴权请求头，再传给用户用例。

涉及文件：

```text
testcases/user_manage/test_user.py
testcases/conftest.py
src/api/login_api.py
src/api/user_api.py
```

### 17. 用户用例调用用户接口层

获取当前用户信息时，测试用例执行：

```python
response = user_api.get_current_user(auth_headers)
```

位置在：

```text
src/api/user_api.py
```

`UserAPI` 只接收夹具传入的鉴权请求头，例如：

```python
{"authorization": "mock-token"}
```

然后调用：

```python
http.get(self.paths["current_user"], headers=headers)
```

这里的接口路径来自：

```text
config/config.yaml
```

也就是：

```text
/api/users/me
```

涉及文件：

```text
testcases/user_manage/test_user.py
src/api/user_api.py
config/config.yaml
src/common/http_client.py
```

### 18. 用户用例断言响应结果

获取当前用户信息返回后，测试用例断言：

```python
assert_status_code(response, 200)
assert_json_value(response, "code", 0)
assert_json_value(response, "data.id", 10001)
```

这些断言来自：

```text
src/common/assert_util.py
```

`data.id` 这种写法表示从响应 JSON 中取：

```python
response.json()["data"]["id"]
```

涉及文件：

```text
testcases/user_manage/test_user.py
src/common/assert_util.py
```

### 19. 写入日志

每次请求前后都会写日志。

请求日志和响应日志由：

```text
src/common/http_client.py
```

调用 logger 输出。

logger 的创建逻辑在：

```text
src/common/logger.py
```

最终日志文件在：

```text
logs/api_auto_YYYYMMDD.log
```

日志里会自动脱敏这些字段：

```text
authorization
token
password
secret
api_key
apikey
mobile
verifyCode
verifyToken
refreshToken
```

所以密码和 token 不会明文打印。

涉及文件：

```text
src/common/http_client.py
src/common/logger.py
logs/api_auto_YYYYMMDD.log
```

### 20. 生成测试报告

所有用例执行结束后，pytest 会根据 `run_all.py` 中追加的参数生成报告。

如果安装了 `allure-pytest`，会生成：

```text
reports/allure-raw/
```

如果安装了 `pytest-html`，会生成：

```text
reports/html/report.html
```

### 21. 测试数据闭环

会修改测试环境数据的用例不在测试函数里直接散落清理代码，而是通过夹具统一处理。

项目主流程使用：

```text
drama_project_data
```

这个夹具会先查询图片模型和视频模型，组装创建项目的请求体。用例创建项目后调用 `register_project(project_id)` 登记项目 ID；无论用例断言成功还是失败，pytest 都会进入 fixture 的 teardown，自动调用：

```text
ProjectAPI.delete_project(...)
```

用户资料修改用例使用：

```text
user_profile_data_guard
```

这个夹具会在用例前读取当前用户资料作为快照，用例结束后再调用用户资料修改接口恢复昵称和手机号。

清理开关在：

```yaml
cleanup:
  enabled: true
  fail_on_error: true
```

`fail_on_error=true` 表示清理失败会让用例报错，避免测试环境残留数据被静默忽略。

涉及文件：

```text
testcases/conftest.py
src/api/project_api.py
src/api/user_api.py
config/config.yaml
```

### 22. 用一条线串起来看

完整流程可以简化成下面这条链路：

```text
python run_all.py
  -> run_all.py
  -> pytest.ini
  -> testcases/conftest.py
  -> src/common/yaml_util.py
  -> config/config.yaml
  -> config/.env
  -> src/common/logger.py
  -> src/common/http_client.py
  -> src/api/login_api.py 和 src/api/project_api.py
  -> testcases/user_manage/test_login.py 和 testcases/project_manage/test_project_main_flow.py
  -> data/user_manage/login_data.yaml 和 data/project_manage/project_main_flow_data.yaml
  -> src/common/assert_util.py
  -> logs/api_auto_YYYYMMDD.log
  -> reports/html/report.html
```

### 23. 对应到“登录成功”用例的一句话版本

真实测试环境登录成功用例的实际路径是：

```text
run_all.py 启动 pytest
  -> pytest 读取 pytest.ini
  -> pytest 加载 testcases/conftest.py
  -> config fixture 读取 config/config.yaml 和 config/.env
  -> login_api fixture 创建 src/api/login_api.py 里的 LoginAPI
  -> testcases/user_manage/test_login.py 读取 data/user_manage/login_data.yaml
  -> pytest 取出 sms_login_success 这条数据
  -> auth_context fixture 调用 login_api.login_by_sms_code(...)
  -> LoginAPI 直接使用手机号和固定验证码 999999 组装请求体
  -> LoginAPI 调用 src/common/http_client.py 发送 POST /gw/user/api/login
  -> 真实测试环境返回 result.item.refreshToken
  -> test_login 调用 src/common/assert_util.py 校验状态码、code、msg、token
  -> src/common/http_client.py 写入请求和响应日志
  -> pytest 输出执行结果并生成报告
```

注意：

```text
当前测试环境不需要点击“获取验证码”，也不需要先请求 getVerifyCode。
config/config.yaml 中 login.use_verify_token=false，表示直接输入 999999 登录。
get_verify_code 接口路径仍然保留，只是作为未来其他环境需要 verifyToken 时的兼容配置。
```

### 24. 对应到“创建剧本模式项目”主流程的一句话版本

创建项目主流程用例的实际路径是：

```text
run_all.py 启动 pytest
  -> pytest 读取 pytest.ini
  -> pytest 加载 testcases/conftest.py
  -> config fixture 读取 config/config.yaml 和 config/.env
  -> auth_context fixture 先调用 LoginAPI 直接登录并拿 refreshToken
  -> project_api fixture 创建 src/api/project_api.py 里的 ProjectAPI
  -> testcases/project_manage/test_project_main_flow.py 读取 data/project_manage/project_main_flow_data.yaml
  -> pytest 取出 feishu_sheet_row_2 这条数据
  -> drama_project_data fixture 查询模型并组装创建项目请求体
  -> ProjectAPI 调用 POST /gw/storyboard/project/createDramaProject 创建剧本模式项目
  -> 测试用例从 result.item.project.id 取出新项目 ID
  -> 测试用例把项目 ID 登记给 drama_project_data fixture
  -> ProjectAPI 调用 POST /gw/storyboard/project/getProjectInfo 查询项目详情
  -> 测试用例校验项目 ID、项目名称、业务 code 都符合预期
  -> drama_project_data fixture 在 teardown 调用 deleteProject 清理项目
  -> src/common/http_client.py 写入请求和响应日志
  -> pytest 输出执行结果并生成报告
```

### 25. 主流程数据来源

当前主流程数据来源于测试用例文档内嵌表格：

```text
功能模块：首页
页面URL：https://112.27.96.227:8182/homepage
用例标题：点击剧本模式下的创作项目，填写弹窗必填项后，创建项目成功
前置接口：https://112.27.96.227:8182/gw/storyboard/project/createDramaProject
校验接口：https://112.27.96.227:8182/gw/storyboard/project/getProjectInfo
```

本地对应文件是：

```text
data/project_manage/project_main_flow_data.yaml
testcases/project_manage/test_project_main_flow.py
src/api/project_api.py
```
