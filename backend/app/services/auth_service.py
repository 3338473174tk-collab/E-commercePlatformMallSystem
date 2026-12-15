"""认证服务：注册、登录、当前用户。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models import Role, User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserInfo,
)


class AuthService:
    """认证服务。"""

    def __init__(self, db: Session) -> None:
        self.db = db

    def register(self, req: RegisterRequest) -> UserInfo:
        """用户注册。"""
        # 唯一性校验
        if self.db.query(User).filter(User.username == req.username).first():
            raise BizException(ErrorCode.USERNAME_EXISTS, "用户名已被注册")
        if req.phone and self.db.query(User).filter(User.phone == req.phone).first():
            raise BizException(ErrorCode.PHONE_EXISTS, "手机号已被注册")
        if self.db.query(User).filter(User.email == req.email).first():
            raise BizException(ErrorCode.EMAIL_EXISTS, "邮箱已被注册")

        user = User(
            username=req.username,
            phone=req.phone,
            email=req.email,
            password_hash=hash_password(req.password),
            status=1,
        )
        # 新注册用户默认分配“普通用户”角色
        customer_role = self.db.query(Role).filter(Role.code == "CUSTOMER").first()
        if customer_role is not None:
            user.roles.append(customer_role)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return self._to_user_info(user)

    def login(self, req: LoginRequest) -> TokenResponse:
        """用户登录（用户名或手机号）。"""
        user = (
            self.db.query(User)
            .filter((User.username == req.account) | (User.phone == req.account))
            .first()
        )
        if user is None or not verify_password(req.password, user.password_hash):
            raise BizException(ErrorCode.CREDENTIALS_ERROR, "账号或密码错误")
        if user.status == 0:
            raise BizException(ErrorCode.USER_DISABLED, "账号已被禁用")

        role_codes = [r.code for r in user.roles]
        token = create_access_token(
            subject=user.id,
            extra={"username": user.username, "roles": role_codes},
        )
        return TokenResponse(
            access_token=token,
            expires_in=60 * 24,  # 分钟
        )

    def get_current_user_info(self, user: User) -> UserInfo:
        """获取当前用户信息。"""
        return self._to_user_info(user)

    def update_profile(self, user: User, req) -> UserInfo:
        """修改个人资料（用户名/邮箱/手机号/头像）。"""
        from app.schemas.auth import UpdateProfileRequest

        # 用户名唯一性校验
        if req.username and req.username != user.username:
            if self.db.query(User).filter(User.username == req.username).first():
                raise BizException(ErrorCode.USERNAME_EXISTS, "用户名已被占用")
            user.username = req.username
        # 邮箱唯一性校验
        if req.email is not None and req.email != user.email:
            if self.db.query(User).filter(User.email == req.email).first():
                raise BizException(ErrorCode.EMAIL_EXISTS, "邮箱已被占用")
            user.email = req.email
        # 手机号唯一性校验
        if req.phone is not None and req.phone != user.phone:
            if self.db.query(User).filter(User.phone == req.phone).first():
                raise BizException(ErrorCode.PHONE_EXISTS, "手机号已被占用")
            user.phone = req.phone
        # 头像
        if req.avatar is not None:
            user.avatar = req.avatar

        self.db.commit()
        self.db.refresh(user)
        return self._to_user_info(user)

    def change_password(self, user: User, req: ChangePasswordRequest) -> None:
        """修改密码。"""
        if not verify_password(req.old_password, user.password_hash):
            raise BizException(ErrorCode.CREDENTIALS_ERROR, "原密码错误")
        user.password_hash = hash_password(req.new_password)
        self.db.commit()

    def _to_user_info(self, user: User) -> UserInfo:
        """将 User 模型转换为对外 UserInfo。"""
        return UserInfo(
            id=user.id,
            username=user.username,
            phone=user.phone,
            email=user.email,
            avatar=user.avatar,
            status=user.status,
            created_at=user.created_at,
            roles=[r.code for r in user.roles],
        )
