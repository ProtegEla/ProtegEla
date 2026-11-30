import uuid
from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_db_session
from src.modules.auth.dependencies import get_current_author
from src.modules.auth.email import send_password_reset_email
from src.modules.auth.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    ResetPasswordRequest,
)
from src.modules.auth.service import (
    change_password,
    login_with_rate_limit,
    register_user,
    reset_password,
    send_password_reset_instructions,
)
from fastapi import APIRouter, Depends, Request, status

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.get("/status", status_code=status.HTTP_200_OK)
async def auth_status():
    """Endpoint inicial de status do módulo de autenticação."""
    return {"module": "auth", "status": "initialized"}

@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, session: AsyncSession = Depends(get_db_session)):
    """Cadastro de usuária e contatos de emergência."""
    user = await register_user(session, username=data.username, email=data.email, password=data.password, emergency_contacts=[c.model_dump() for c in data.emergency_contacts])
    return RegisterResponse(id=user.id, username=user.username, email=data.email)

@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    data: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db_session),
):
    """Autentica uma usuária com proteção contra tentativas excessivas."""

    client_ip = request.client.host if request.client else "unknown"

    tokens = await login_with_rate_limit(
        session,
        email=data.email,
        password=data.password,
        client_ip=client_ip,
    )

    return LoginResponse(**tokens)

@router.post(
    "/forgot-password",
    status_code=status.HTTP_200_OK,
)
async def forgot_password(
    data: ForgotPasswordRequest,
    session: AsyncSession = Depends(get_db_session),
):
    """Solicita a recuperação de senha."""

    await send_password_reset_instructions(
        session,
        email=data.email,
        send_email=send_password_reset_email,
    )

    return {
        "message": (
            "Se o e-mail estiver cadastrado, você receberá "
            "um link para redefinir sua senha."
        )
    }

@router.post(
    "/reset-password",
    status_code=status.HTTP_200_OK,
)
async def reset_password_endpoint(
    data: ResetPasswordRequest,
    session: AsyncSession = Depends(get_db_session),
):
    """Redefine a senha utilizando um token de recuperação."""

    await reset_password(
        session,
        token=data.token,
        new_password=data.new_password,
    )

    return {
        "message": "Senha redefinida com sucesso."
    }


@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK,
)
async def change_password_endpoint(
    data: ChangePasswordRequest,
    user_id: Annotated[uuid.UUID, Depends(get_current_author)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
):
    """Altera a senha da usuária autenticada."""

    await change_password(
        session,
        user_id=user_id,
        current_password=data.current_password,
        new_password=data.new_password,
    )

    return {
        "message": "Senha alterada com sucesso."
    }
