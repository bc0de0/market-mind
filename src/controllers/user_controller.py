from src.services import UserService


class UserController:
    def __init__(self, user_service: UserService):
        self.user_service = user_service

    def get_user(self, request):
        try:
            user_id = request.params["user_id"]

            user_dto = self.user_service.get_user_details(user_id)

            return {"status": 200, "data": user_dto}

        except Exception as err:
            return {"status": 500, "error": f"Failed to fetch user details: {err}"}
