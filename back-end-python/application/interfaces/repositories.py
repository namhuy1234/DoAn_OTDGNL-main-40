"""Application: repository interfaces (Dependency Inversion).

Tầng Application chỉ biết các interface này; tầng Infrastructure cài đặt chúng bằng SQL Server.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from domain.entities.exam import Exam
from domain.entities.exam_result import AnswerRecord, ExamAttempt
from domain.entities.exam_session import ExamSession
from domain.entities.question import Question
from domain.entities.user import User


class IUserRepository(ABC):
    @abstractmethod
    def exists_username(self, username: str) -> bool:
        ...

    @abstractmethod
    def create(self, user: User) -> None:
        ...

    @abstractmethod
    def get_by_username(self, username: str) -> Optional[User]:
        ...

    @abstractmethod
    def get_by_id(self, user_id: int) -> Optional[User]:
        ...

    @abstractmethod
    def update_password(self, username: str, new_password: str) -> None:
        ...

    @abstractmethod
    def update_password_by_id(self, user_id: int, new_password: str) -> bool:
        ...

    @abstractmethod
    def get_all(self) -> List[User]:
        ...

    @abstractmethod
    def update_role(self, user_id: int, role: str) -> bool:
        ...

    @abstractmethod
    def delete(self, user_id: int) -> bool:
        ...


class IQuestionRepository(ABC):
    @abstractmethod
    def get_all(self) -> List[Question]:
        ...

    @abstractmethod
    def create(self, question: Question) -> int:
        ...

    @abstractmethod
    def create_many(self, questions: List[Question]) -> List[int]:
        """Thêm nhiều câu trong MỘT giao dịch: lỗi một câu thì không câu nào được lưu."""
        ...

    @abstractmethod
    def update(self, question_id: int, question: Question) -> bool:
        ...

    @abstractmethod
    def delete(self, question_id: int) -> bool:
        ...

    @abstractmethod
    def get_by_ids(self, ids: List[int]) -> List[Question]:
        ...

    @abstractmethod
    def count_by_exam_code(self, exam_code: str, subject: Optional[str] = None) -> int:
        ...


class IExamResultRepository(ABC):
    @abstractmethod
    def create(self, attempt: ExamAttempt, answers: Optional[List[AnswerRecord]] = None) -> int:
        """Lưu lượt làm và bài làm chi tiết (kèm bản chụp câu hỏi) trong cùng một giao dịch."""
        ...

    @abstractmethod
    def get_by_id(self, result_id: int) -> Optional[ExamAttempt]:
        ...

    @abstractmethod
    def get_answers(self, result_id: int) -> List[AnswerRecord]:
        ...

    @abstractmethod
    def get_by_user(self, user_id: int) -> List[ExamAttempt]:
        ...

    @abstractmethod
    def get_best_per_exam(self, subject: Optional[str] = None, limit: int = 10) -> List[ExamAttempt]:
        ...

    @abstractmethod
    def get_all(self) -> List[ExamAttempt]:
        ...


class IExamSessionRepository(ABC):
    @abstractmethod
    def create(self, user_id: int, exam_code: str, seconds: int) -> ExamSession:
        """Mở lượt thi: máy chủ ghi giờ bắt đầu và hạn nộp = giờ bắt đầu + seconds."""
        ...

    @abstractmethod
    def get_by_id(self, session_id: int) -> Optional[ExamSession]:
        ...

    @abstractmethod
    def claim(self, session_id: int, user_id: int, grace_seconds: int) -> Optional[ExamSession]:
        """Đánh dấu đã nộp nếu lượt thi của đúng người, chưa nộp và còn hạn (cộng thời gian ân hạn).

        Trả về None nếu không nhận được (đã nộp, hết hạn, hoặc không phải của người này).
        """
        ...

    @abstractmethod
    def attach_result(self, session_id: int, result_id: int) -> None:
        ...

    @abstractmethod
    def has_active(self, user_id: int, exam_code: str, grace_seconds: int) -> bool:
        """Người này đang có lượt thi thử của đề này chưa nộp và còn trong hạn hay không."""
        ...


class IExamRepository(ABC):
    @abstractmethod
    def get_all(self) -> List[Exam]:
        ...

    @abstractmethod
    def get_by_code(self, exam_code: str) -> Optional[Exam]:
        ...

    @abstractmethod
    def get_by_id(self, exam_id: int) -> Optional[Exam]:
        ...

    @abstractmethod
    def create(self, exam: Exam) -> int:
        ...

    @abstractmethod
    def update(self, exam_id: int, exam: Exam) -> bool:
        ...

    @abstractmethod
    def delete(self, exam_id: int) -> bool:
        ...

    @abstractmethod
    def ensure(self, exam_code: str, subject: str) -> None:
        ...
