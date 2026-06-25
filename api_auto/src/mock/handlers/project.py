# mock 环境剧梦项目接口处理器。

from requests import Response

from src.mock.response_builder import gw_body, gw_success

MOCK_PROJECT_ID_START = 20001
MOCK_LIBRARY_ID_START = 30001


class ProjectHandler:
    """处理剧梦项目相关 mock 接口。"""

    def __init__(self) -> None:
        self.projects: dict[int, dict] = {}
        self.project_libraries: dict[int, list[dict]] = {}
        self.next_project_id = MOCK_PROJECT_ID_START
        self.next_library_id = MOCK_LIBRARY_ID_START

    def model_list(self, url: str, body: dict, json_response) -> Response:
        """模拟模型列表接口。"""

        endpoint_modes = body.get("endpointModes", [])
        eid = "mock-video-model" if 5 in endpoint_modes else "mock-image-model"
        return json_response(
            url,
            200,
            gw_success(items=[{"eid": eid, "name": eid}]),
        )

    def create_drama_project(self, url: str, body: dict, json_response) -> Response:
        """模拟创建剧本模式项目。"""

        if not body.get("name"):
            return json_response(url, 400, gw_body(1001, "project name is required"))

        project_id = self.next_project_id
        self.next_project_id += 1
        project = {
            "id": project_id,
            "name": body["name"],
            "proportion": body.get("proportion"),
            "resolution": body.get("resolution"),
            "modeType": body.get("modeType"),
            "videoAudioConfig": body.get("videoAudioConfig"),
            "progress": 0,
        }
        self.projects[project_id] = project
        return json_response(url, 200, gw_success(item={"project": project}))

    def create_free_project(self, url: str, body: dict, json_response) -> Response:
        """模拟创建自由模式项目。"""

        if not body.get("name"):
            return json_response(url, 400, gw_body(1001, "project name is required"))

        project_id = self.next_project_id
        self.next_project_id += 1
        project = {
            "id": project_id,
            "name": body["name"],
            "proportion": body.get("proportion"),
            "modeType": 3,
            "progress": 42,
        }
        self.projects[project_id] = project
        self.project_libraries[project_id] = []
        return json_response(url, 200, gw_success(item={"project": project}))

    def get_project_info(self, url: str, body: dict, json_response) -> Response:
        """模拟项目详情接口。"""

        project_id = body.get("projectId")
        project = self.projects.get(project_id)
        if not project:
            return json_response(url, 404, gw_body(404, "project not found"))
        return json_response(url, 200, gw_success(item={"project": project}))

    def delete_project(self, url: str, body: dict, json_response) -> Response:
        """模拟删除项目接口。"""

        project_id = body.get("id")
        if project_id not in self.projects:
            return json_response(url, 404, gw_body(404, "project not found"))
        self.projects.pop(project_id)
        self.project_libraries.pop(project_id, None)
        return json_response(url, 200, gw_success(item={"projectId": project_id}))

    def create_project_library_with_images(self, url: str, body: dict, json_response) -> Response:
        """模拟创建项目角色。"""

        project_id = body.get("projectId")
        if project_id not in self.projects:
            return json_response(url, 404, gw_body(404, "project not found"))

        library_id = self.next_library_id
        self.next_library_id += 1
        role = {
            "id": library_id,
            "projectId": project_id,
            "name": body.get("name"),
            "type": body.get("type"),
            "gender": body.get("gender"),
            "ageGroup": body.get("ageGroup"),
            "voiceId": body.get("voiceId"),
            "description": body.get("description"),
            "images": body.get("images", []),
        }
        self.project_libraries.setdefault(project_id, []).append(role)
        return json_response(url, 200, gw_success(item=role))

    def project_library_list(self, url: str, body: dict, json_response) -> Response:
        """模拟查询项目角色库列表。"""

        project_id = body.get("projectId")
        items = self.project_libraries.get(project_id, [])
        return json_response(url, 200, gw_success(items=items))
