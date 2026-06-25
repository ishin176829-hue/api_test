# 这个文件封装“剧梦项目相关”的业务接口。
# 当前主流程会用到：查询模型列表、创建剧本模式项目、查询项目详情。

from src.common.http_client import http


class ProjectAPI:
    """项目接口业务类。"""

    def __init__(self, paths: dict[str, str]) -> None:
        # paths 来自 config.yaml 的 api_path，集中维护接口路径。
        self.paths = paths

    def list_image_models(self, headers: dict[str, str]):
        """查询图片模型列表，用于创建项目时填充 picLLM。"""

        # 前端创建剧本模式项目时，图片模型使用 EndpointType.Model=1。
        # endpointModes=[2, 1] 表示支持图生图和文生图的模型。
        payload = {"type": 1, "endpointModes": [2, 1]}
        return http.post(self.paths["model_list"], headers=headers, json=payload)

    def list_video_models(self, headers: dict[str, str]):
        """查询视频模型列表，用于创建项目时填充 videoLLM。"""

        # 前端创建剧本模式项目时，视频模型使用多图生视频模式 endpointModes=[5]。
        # isMerge=false、location=100 是前端调用该接口时携带的过滤条件。
        payload = {"type": 1, "endpointModes": [5], "isMerge": False, "location": 100}
        return http.post(self.paths["model_list"], headers=headers, json=payload)

    def create_drama_project(self, headers: dict[str, str], payload: dict):
        """创建剧本模式项目。"""

        # payload 由测试用例根据测试数据组装，接口层只负责发送请求。
        return http.post(
            self.paths["create_drama_project"],
            headers=headers,
            json=payload,
        )

    def create_free_project(self, headers: dict[str, str], payload: dict):
        """创建自由模式项目。"""

        # payload 由测试数据和夹具组装，接口层只负责发送请求。
        return http.post(
            self.paths["create_free_project"],
            headers=headers,
            json=payload,
        )

    def get_project_info(self, headers: dict[str, str], project_id: int):
        """根据项目 ID 查询项目详情。"""

        # 主流程用例通过 getProjectInfo 校验新增项目。
        payload = {"projectId": project_id}
        return http.post(self.paths["get_project_info"], headers=headers, json=payload)

    def delete_project(self, headers: dict[str, str], project_id: int):
        """根据项目 ID 删除测试项目。"""

        # 清理逻辑只负责删除自动化创建的数据，避免测试环境堆积脏项目。
        payload = {"id": project_id}
        return http.post(self.paths["delete_project"], headers=headers, json=payload)

    def create_project_library_with_images(self, headers: dict[str, str], payload: dict):
        """在项目中创建带形象图的角色。"""

        return http.post(
            self.paths["create_project_library_with_images"],
            headers=headers,
            json=payload,
        )

    def list_project_library(self, headers: dict[str, str], payload: dict):
        """查询项目角色库列表。"""

        return http.post(
            self.paths["project_library_list"],
            headers=headers,
            json=payload,
        )
