from src.data.repositories import UserRepository
from src.models import UserDTO


class UserService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    def get_user_details(self, user_id: str) -> UserDTO:
        raw_user = self.user_repo.fetch_user_by_id(user_id)

        user_dto = UserDTO(
            id=raw_user.id,
            full_name=raw_user.full_name,
            email=raw_user.email,
            risk_tolerance=raw_user.risk_tolerance,
            watchlist=raw_user.watchlist,
        )

        return user_dto
