from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Response, status

from app.api.deps import CurrentUser, Db
from app.core.config import get_settings
from app.core.rate_limit import enforce, rate_limit
from app.schemas.common import Message
from app.schemas.user import (
    ChangePasswordIn,
    ForgotPasswordIn,
    LoginIn,
    RegisterIn,
    RegisterOut,
    ResetPasswordIn,
    SessionOut,
    TokenIn,
)
from app.services import auth, users

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
COOKIE, COOKIE_PATH = "stylefit_refresh", "/api/auth"
RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE)]


def _respond(response: Response, session: auth.IssuedSession) -> SessionOut:
    """The refresh token travels only in an HttpOnly cookie, out of reach of page scripts."""
    settings = get_settings()
    response.set_cookie(
        COOKIE,
        session.refresh_token,
        max_age=settings.refresh_token_days * 86400,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )
    response.headers["Cache-Control"] = "no-store"
    return SessionOut(
        access_token=session.access_token, expires_in=session.expires_in, user=users.to_user_out(session.user)
    )


def _clear(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        COOKIE, path=COOKIE_PATH, httponly=True, secure=settings.cookie_secure, samesite=settings.cookie_samesite
    )


@router.post(
    "/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("register", "10/hour"))]
)
def register(data: RegisterIn, db: Db, response: Response) -> RegisterOut:
    """Create an account and sign in. When email verification is required, `session` is null."""
    user = auth.register(db, data)
    if get_settings().require_email_verification:
        return RegisterOut(message="Check your inbox to verify your email, then sign in.", session=None)
    return RegisterOut(message="Your account is ready.", session=_respond(response, auth.issue_session(db, user)))


@router.post("/login", dependencies=[Depends(rate_limit("login", "20/minute"))])
def login(data: LoginIn, db: Db, response: Response) -> SessionOut:
    """Sign in. Returns an access token and sets the refresh cookie."""
    enforce("login-email", data.email, "10/15minutes")
    return _respond(response, auth.issue_session(db, auth.authenticate(db, data.email, data.password)))


@router.post("/refresh", dependencies=[Depends(rate_limit("refresh", "60/minute"))])
def refresh(db: Db, response: Response, token: RefreshCookie = None) -> SessionOut:
    """Exchange the refresh cookie for a new access token. The cookie is replaced too."""
    return _respond(response, auth.refresh(db, token))


@router.post("/logout")
def logout(db: Db, response: Response, token: RefreshCookie = None) -> Message:
    """End the session and clear the cookie."""
    auth.logout(db, token)
    _clear(response)
    return Message(message="Signed out.")


@router.post(
    "/forgot-password",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit("forgot", "5/15minutes"))],
)
def forgot_password(data: ForgotPasswordIn, tasks: BackgroundTasks) -> Message:
    """Email a reset link. The answer is the same whether or not the account exists."""
    # Runs after the response, so timing does not reveal whether the account exists.
    tasks.add_task(auth.request_password_reset_task, data.email)
    return Message(message="If an account uses that email, a reset link is on its way.")


@router.post("/reset-password", dependencies=[Depends(rate_limit("reset", "10/15minutes"))])
def reset_password(data: ResetPasswordIn, db: Db, response: Response) -> Message:
    """Set a new password with the emailed token. Signs out every device."""
    auth.reset_password(db, data.token, data.password)
    _clear(response)
    return Message(message="Your password was changed. Sign in with the new one.")


@router.post("/verify-email", dependencies=[Depends(rate_limit("verify", "20/15minutes"))])
def verify_email(data: TokenIn, db: Db) -> Message:
    """Confirm an email address with the emailed token."""
    auth.verify_email(db, data.token)
    return Message(message="Your email is verified.")


@router.post(
    "/resend-verification",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit("resend", "3/15minutes"))],
)
def resend_verification(data: ForgotPasswordIn, db: Db) -> Message:
    """Send a new verification link."""
    user = auth.find_by_email(db, data.email)
    if user and user.is_active and user.email_verified_at is None:
        auth.send_verification(db, user)
    return Message(message="If that account still needs verifying, a new link is on its way.")


@router.post("/change-password", dependencies=[Depends(rate_limit("change-password", "10/15minutes"))])
def change_password(data: ChangePasswordIn, user: CurrentUser, db: Db, response: Response) -> SessionOut:
    """Ends every other session and keeps this one signed in."""
    auth.change_password(db, user, data.current_password, data.new_password)
    return _respond(response, auth.issue_session(db, user))
