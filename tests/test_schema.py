from pydantic import Field, BaseModel

class VehicleInput(BaseModel):
    vehicle_id: int = Field(
        description='Unique Vehicle ID',
        gt=0
    )

print(VehicleInput.model_json_schema())