from uuid import UUID

from fastapi import APIRouter

from app.schemas.user import UserResponse

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: UUID) -> UserResponse:
    return UserResponse(id=user_id, email="user@example.com", is_active=True)
