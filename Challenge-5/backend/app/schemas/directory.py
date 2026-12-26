from typing import List, Optional
from pydantic import BaseModel


class EmployeeOut(BaseModel):
    employee_id: str
    cn: str
    mail: str
    department: str
    title: str
    visibility: str
    notes: Optional[str] = None


class DirectorySearchResponse(BaseModel):
    query: str
    total: int
    restricted_record_discovered: bool
    results: List[EmployeeOut]
