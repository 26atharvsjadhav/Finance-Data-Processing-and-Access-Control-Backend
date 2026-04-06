from fastapi import APIRouter

from app.schemas.auth import LoginRequest, TokenResponse, RegisterRequest, RegisterResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=201,
    summary="Sign up — creates a new viewer account and returns a JWT",
)
def register(body: RegisterRequest):
    user, token = auth_service.register(body.email, body.full_name, body.password)
    return RegisterResponse(
        id=user["id"],
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        access_token=token,
    )


@router.post("/login", response_model=TokenResponse, summary="Authenticate and receive a JWT")
def login(body: LoginRequest):
    token = auth_service.login(body.email, body.password)
    return TokenResponse(access_token=token)
