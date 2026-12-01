"""Composition root: nơi DUY NHẤT ghép interface của tầng Application với lớp cụ thể của tầng Infrastructure.

Router chỉ nhận use case qua Depends(...), không tự tạo repository hay dịch vụ hạ tầng. Muốn đổi CSDL hoặc
viết kiểm thử với repository giả, chỉ cần thay các hàm ở tệp này (hoặc dùng app.dependency_overrides).
"""
from application.use_cases.auth_use_case import AuthUseCase
from application.use_cases.exam_catalog_use_case import ExamCatalogUseCase
from application.use_cases.exam_use_case import ExamUseCase
from application.use_cases.question_use_case import QuestionUseCase
from application.use_cases.user_use_case import UserUseCase
from infrastructure.repositories.sql_exam_repository import SqlExamRepository
from infrastructure.repositories.sql_exam_result_repository import SqlExamResultRepository
from infrastructure.repositories.sql_exam_session_repository import SqlExamSessionRepository
from infrastructure.repositories.sql_question_repository import SqlQuestionRepository
from infrastructure.repositories.sql_user_repository import SqlUserRepository
from infrastructure.security.jwt_token_service import JwtTokenService
from infrastructure.security.password_hasher import Pbkdf2PasswordHasher
from infrastructure.storage.cloudinary_storage import CloudinaryImageStorage

# Dịch vụ không giữ trạng thái theo yêu cầu: tạo một lần, dùng chung.
_token_service = JwtTokenService()
_hasher = Pbkdf2PasswordHasher()


def token_service() -> JwtTokenService:
    return _token_service


def user_repository() -> SqlUserRepository:
    return SqlUserRepository()


def auth_use_case() -> AuthUseCase:
    return AuthUseCase(SqlUserRepository(), _token_service, _hasher)


def question_use_case() -> QuestionUseCase:
    return QuestionUseCase(SqlQuestionRepository(), SqlExamRepository())


def exam_use_case() -> ExamUseCase:
    return ExamUseCase(SqlQuestionRepository(), SqlExamResultRepository(), SqlExamSessionRepository(),
                       SqlExamRepository())


def exam_catalog_use_case() -> ExamCatalogUseCase:
    return ExamCatalogUseCase(SqlExamRepository())


def user_use_case() -> UserUseCase:
    return UserUseCase(SqlUserRepository(), SqlExamResultRepository(), _hasher)


def image_storage() -> CloudinaryImageStorage:
    return CloudinaryImageStorage()
