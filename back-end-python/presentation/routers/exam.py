"""Presentation: Exam router (mở lượt thi, nộp bài, ôn tập, lịch sử, thống kê, bảng thành tích)."""
from typing import Optional

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import PlainTextResponse

from application.dto.exam import ExamSubmissionDto, StartExamDto
from application.dto.exam_info import CheckAnswerDto
from application.use_cases.exam_use_case import ExamSessionConflict, ExamUseCase
from presentation.dependencies.auth import get_current_user, get_optional_user, is_admin, require_admin
from presentation.dependencies.container import exam_use_case

router = APIRouter(prefix="/exam", tags=["Exam"])


def _error(err: Exception) -> PlainTextResponse:
    code = 409 if isinstance(err, ExamSessionConflict) else 404 if isinstance(err, LookupError) else 400
    return PlainTextResponse(content=str(err), status_code=code)


@router.post("/start", status_code=201)
async def start_exam(body: Optional[StartExamDto] = None, user: dict = Depends(get_current_user),
                     use_case: ExamUseCase = Depends(exam_use_case)):
    """Bắt đầu thi thử: máy chủ ghi giờ bắt đầu và hạn nộp theo thời gian của bộ đề."""
    try:
        return use_case.start(int(user["user_id"]), body.ExamCode if body else "")
    except (LookupError, ValueError) as err:
        return _error(err)


@router.post("/submit")
async def submit_exam(submission: Optional[ExamSubmissionDto] = None, user: Optional[dict] = Depends(get_optional_user),
                      use_case: ExamUseCase = Depends(exam_use_case)):
    if submission is None or not submission.Answers:
        return PlainTextResponse(content="Bài làm không có dữ liệu trả lời.", status_code=400)
    try:
        # Có token và mã lượt thi còn hạn thì lưu lượt làm; khách hoặc không có lượt thi chỉ được chấm điểm.
        result = use_case.submit(submission, user.get("user_id") if user else None)
    except (ValueError, LookupError, ExamSessionConflict) as err:
        return _error(err)
    return {
        "TotalQuestions": result.total_questions,
        "CorrectCount": result.correct_count,
        "BlankCount": result.blank_count,
        "ScorePercentage": result.score_percentage,
        "ExamCode": result.exam_code,
        "SubjectCategory": result.subject_category,
        "ResultId": result.result_id,
        "Saved": result.result_id is not None,
        "DurationSeconds": result.duration_seconds,
        "Note": result.note,
        "Details": result.details,
    }


@router.get("/history")
async def my_history(user: dict = Depends(get_current_user), use_case: ExamUseCase = Depends(exam_use_case)):
    """Lịch sử làm bài của người đang đăng nhập, mới nhất trước."""
    return use_case.history(int(user["user_id"]))


@router.get("/statistics")
async def my_statistics(user: dict = Depends(get_current_user), use_case: ExamUseCase = Depends(exam_use_case)):
    """Thống kê học tập: tổng quan, theo môn và điểm các lượt gần nhất."""
    return use_case.statistics(int(user["user_id"]))


@router.get("/leaderboard")
async def leaderboard(subject: Optional[str] = Query(None, max_length=100), limit: int = Query(10, ge=1, le=50),
                      use_case: ExamUseCase = Depends(exam_use_case)):
    """Bảng thành tích: điểm cao nhất của mỗi học sinh trên mỗi bộ đề."""
    return use_case.leaderboard(subject, limit)


@router.get("/overview")
async def overview(admin_user: dict = Depends(require_admin), use_case: ExamUseCase = Depends(exam_use_case)):
    """Thống kê toàn hệ thống cho trang quản lý."""
    return use_case.overview()


@router.post("/check")
async def check_answer(body: Optional[CheckAnswerDto] = None, user: dict = Depends(get_current_user),
                       use_case: ExamUseCase = Depends(exam_use_case)):
    """Chế độ ôn tập: chỉ học sinh đã đăng nhập, đã chọn một đáp án mới được chấm câu đó và xem lời giải."""
    if body is None:
        return PlainTextResponse(content="Thiếu dữ liệu câu trả lời.", status_code=400)
    try:
        return use_case.check_answer(body.QuestionId, body.SelectedAnswer, int(user["user_id"]))
    except (ValueError, LookupError, ExamSessionConflict) as err:
        return _error(err)


@router.get("/history/{result_id}")
async def review_attempt(result_id: int = Path(...), user: dict = Depends(get_current_user),
                         use_case: ExamUseCase = Depends(exam_use_case)):
    """Xem lại bài làm chi tiết của một lượt (chủ bài làm hoặc admin)."""
    try:
        return use_case.review(result_id, int(user["user_id"]), is_admin(user))
    except LookupError as err:
        return _error(err)
