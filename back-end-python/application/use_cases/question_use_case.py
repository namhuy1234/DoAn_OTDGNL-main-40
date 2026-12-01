"""Application use case cho ngân hàng câu hỏi."""
from typing import List, Optional

from application.dto.question import QuestionDto
from application.interfaces.repositories import IExamRepository, IQuestionRepository
from application.rules import (ANSWERS, MAX_CONTENT, MAX_EXAM_CODE, MAX_EXPLANATION, MAX_IMAGE_URL, MAX_OPTION,
                               SUBJECTS, check_length, normalize_subject)
from domain.entities.question import Question

MAX_BULK = 500


def _to_domain(dto: QuestionDto) -> Question:
    return Question(
        id=dto.Id,
        content=dto.Content,
        option_a=dto.OptionA,
        option_b=dto.OptionB,
        option_c=dto.OptionC,
        option_d=dto.OptionD,
        correct_answer=dto.CorrectAnswer,
        subject_category=dto.SubjectCategory,
        explanation=dto.Explanation,
        exam_code=dto.ExamCode,
        image_url=(dto.ImageUrl or "").strip(),
    )


def _to_dto(entity: Question, with_answer: bool = True) -> QuestionDto:
    return QuestionDto(
        Id=entity.id,
        Content=entity.content,
        OptionA=entity.option_a,
        OptionB=entity.option_b,
        OptionC=entity.option_c,
        OptionD=entity.option_d,
        # Học sinh chỉ thấy đáp án và lời giải sau khi nộp bài (trong kết quả chấm) hoặc khi ôn tập từng câu.
        CorrectAnswer=entity.correct_answer if with_answer else "",
        SubjectCategory=entity.subject_category,
        Explanation=entity.explanation if with_answer else "",
        ExamCode=entity.exam_code,
        ImageUrl=entity.image_url,
    )


class QuestionUseCase:
    def __init__(self, question_repo: IQuestionRepository, exam_repo: Optional[IExamRepository] = None):
        self._question_repo = question_repo
        self._exam_repo = exam_repo

    def _ensure_exam(self, dto: QuestionDto) -> None:
        # Từ bản V12, Questions.ExamCode có khóa ngoại tới Exams: phải có bộ đề TRƯỚC khi lưu câu hỏi.
        if self._exam_repo is not None:
            self._exam_repo.ensure(dto.ExamCode, dto.SubjectCategory)

    def get_all(self, with_answer: bool = True) -> List[QuestionDto]:
        return [_to_dto(q, with_answer) for q in self._question_repo.get_all()]

    @staticmethod
    def validate(dto: QuestionDto) -> None:
        """Kiểm tra và chuẩn hóa một câu hỏi; sai thì ném ValueError với thông báo tiếng Việt."""
        dto.Content = (dto.Content or "").strip()
        if not dto.Content:
            raise ValueError("Nội dung câu hỏi không được để trống.")
        check_length("Nội dung câu hỏi", dto.Content, MAX_CONTENT)
        for k in "ABCD":
            value = (getattr(dto, "Option" + k) or "").strip()
            if not value:
                raise ValueError("Phải nhập đủ 4 phương án A, B, C, D.")
            check_length(f"Phương án {k}", value, MAX_OPTION)
            setattr(dto, "Option" + k, value)
        dto.CorrectAnswer = (dto.CorrectAnswer or "").strip().upper()
        if dto.CorrectAnswer not in ANSWERS:
            raise ValueError("Đáp án đúng chỉ được là A, B, C hoặc D.")
        dto.SubjectCategory = normalize_subject(dto.SubjectCategory)
        if not dto.SubjectCategory:
            raise ValueError("Vui lòng chọn môn học.")
        if dto.SubjectCategory not in SUBJECTS:
            raise ValueError("Môn học không hợp lệ. Chỉ nhận: " + ", ".join(SUBJECTS) + ".")
        dto.ExamCode = (dto.ExamCode or "").strip()
        if not dto.ExamCode:
            raise ValueError("Vui lòng nhập mã đề cho câu hỏi.")
        check_length("Mã đề", dto.ExamCode, MAX_EXAM_CODE)
        dto.Explanation = (dto.Explanation or "").strip()
        check_length("Lời giải", dto.Explanation, MAX_EXPLANATION)
        url = (dto.ImageUrl or "").strip()
        if url and not url.lower().startswith("https://"):
            raise ValueError("Đường dẫn ảnh phải bắt đầu bằng https://")
        check_length("Đường dẫn ảnh", url, MAX_IMAGE_URL)
        dto.ImageUrl = url

    def create(self, dto: QuestionDto) -> QuestionDto:
        self.validate(dto)
        self._ensure_exam(dto)
        dto.Id = self._question_repo.create(_to_domain(dto))
        return dto

    def create_many(self, dtos: List[QuestionDto]) -> dict:
        """Nhập nhiều câu một lần: kiểm tra hết trước, có câu sai thì không lưu câu nào."""
        if not dtos:
            raise ValueError("Danh sách câu hỏi trống.")
        if len(dtos) > MAX_BULK:
            raise ValueError(f"Mỗi lần nhập tối đa {MAX_BULK} câu.")
        errors = []
        for i, dto in enumerate(dtos, 1):
            try:
                self.validate(dto)
            except ValueError as err:
                errors.append(f"Câu {i}: {err}")
        if errors:
            more = f" (và {len(errors) - 5} lỗi khác)" if len(errors) > 5 else ""
            raise ValueError("Không lưu câu nào vì có câu không hợp lệ. " + " ".join(errors[:5]) + more)
        for code, subject in {(d.ExamCode, d.SubjectCategory) for d in dtos}:
            if self._exam_repo is not None:
                self._exam_repo.ensure(code, subject)
        ids = self._question_repo.create_many([_to_domain(d) for d in dtos])
        return {"Created": len(ids), "Ids": ids}

    def update(self, question_id: int, dto: QuestionDto) -> QuestionDto:
        self.validate(dto)
        self._ensure_exam(dto)
        if not self._question_repo.update(question_id, _to_domain(dto)):
            raise LookupError("Không tìm thấy câu hỏi để cập nhật.")
        dto.Id = question_id
        return dto

    def delete(self, question_id: int) -> None:
        if not self._question_repo.delete(question_id):
            raise LookupError("Không tìm thấy câu hỏi để xóa.")
