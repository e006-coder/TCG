"""ローカルログイン認証。

現時点では1組織のみ運用するため、登録時は既存の（唯一の）organizationに
自動的に割り当てる。将来複数組織対応する際は、招待/組織作成フローを追加し、
ここでの「唯一の組織に紐付ける」前提を置き換える。
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import Organization, User
from app.schemas.auth import TokenResponse, UserLogin, UserOut, UserRegister


class AuthError(Exception):
    pass


class EmailAlreadyRegisteredError(AuthError):
    pass


class InvalidCredentialsError(AuthError):
    pass


def _get_or_create_default_organization(db: Session) -> Organization:
    org = db.query(Organization).order_by(Organization.created_at).first()
    if org is not None:
        return org
    org = Organization(name="Default Organization")
    db.add(org)
    db.flush()
    return org


def register_user(db: Session, data: UserRegister) -> TokenResponse:
    existing = db.query(User).filter(User.email == data.email).first()
    if existing is not None:
        raise EmailAlreadyRegisteredError(data.email)

    organization = _get_or_create_default_organization(db)

    user = User(
        organization_id=organization.organization_id,
        email=data.email,
        hashed_password=hash_password(data.password),
        display_name=data.display_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.user_id, user.organization_id)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


def authenticate_user(db: Session, data: UserLogin) -> TokenResponse:
    user = db.query(User).filter(User.email == data.email).first()
    if (
        user is None
        or user.hashed_password is None
        or not verify_password(data.password, user.hashed_password)
    ):
        raise InvalidCredentialsError(data.email)
    if not user.is_active:
        raise InvalidCredentialsError(data.email)

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.user_id, user.organization_id)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))
