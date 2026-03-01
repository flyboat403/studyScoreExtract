"""Custom exceptions for ScoreMaster AI."""


class ScoreAnalysisError(Exception):
    """Base exception for score analysis errors."""
    pass


class FileUploadError(ScoreAnalysisError):
    """Raised when file upload fails."""
    pass


class DataValidationError(ScoreAnalysisError):
    """Raised when data validation fails."""
    pass


class LLMGenerationError(ScoreAnalysisError):
    """Raised when LLM generation fails."""
    pass


class ReportGenerationError(ScoreAnalysisError):
    """Raised when report generation fails."""
    pass
