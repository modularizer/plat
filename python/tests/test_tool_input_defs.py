"""A tool's input schema is usable by itself: nested models keep their definitions."""

from pydantic import BaseModel

from plat import POST, Controller, create_server


class Region(BaseModel):
    left: int
    top: int


class ZoomRequest(BaseModel):
    region: Region


@Controller()
class ZoomApi:
    @POST()
    def zoom(self, request: ZoomRequest) -> Region:
        return request.region


def test_a_nested_input_schema_carries_the_definitions_it_refers_to() -> None:
    server = create_server({"openapi": False, "swagger": False, "redoc": False}, ZoomApi)

    schema = server.tools["zoom"]["input_schema"]

    assert schema["properties"]["region"] == {"$ref": "#/$defs/Region"}
    assert set(schema["$defs"]["Region"]["properties"]) == {"left", "top"}
