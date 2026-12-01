from pydantic import Field, BaseModel
from langchain_core.tools import tool

class VehicleInput(BaseModel):
    vehicle_id: int = Field(
        description='Unique Vehicle ID',
        gt=0
    )

@tool
def get_vehicle_info(vehicle_id: int) -> dict :
    'get vehicle information by vehicle id'
    return {
        'vehicle_id': vehicle_id,
        'speed': 45,
        'status': 'active',
        'ignition': True
    }

print(get_vehicle_info.name)
print(get_vehicle_info.description)
print(get_vehicle_info.args)
print(
    get_vehicle_info.invoke({
        "vehicle_id": 201
    })
)
