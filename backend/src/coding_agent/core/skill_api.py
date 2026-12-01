from collections.abc import Callable
from typing import Protocol

from fastapi import APIRouter, HTTPException, status

from .skills.github import fetch_files
from .skills.models import (
    ExtractFilesRequest,
    ExtractGitHubRequest,
    ExtractionResult,
    Skill,
    SkillImportError,
    SkillName,
    SkillStatus,
    SkillUpdate,
    SourceFile,
)


class SkillStoreProtocol(Protocol):
    def list_skills(self) -> list[Skill]: ...

    def save(self, name: str, skill: SkillUpdate) -> None: ...

    def set_enabled(self, name: str, enabled: bool) -> bool: ...

    def delete(self, name: str) -> bool: ...


class SkillExtractorProtocol(Protocol):
    def extract(self, files: list[SourceFile]) -> ExtractionResult: ...


def _run[T](action: Callable[[], T]) -> T:
    try:
        return action()
    except SkillImportError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(e)) from e


def create_skill_router(
    skill_store: SkillStoreProtocol, skill_extractor: SkillExtractorProtocol
) -> APIRouter:
    router = APIRouter(prefix="/skills")

    @router.get("")
    def list_skills() -> list[Skill]:
        return skill_store.list_skills()

    # These don't save the skills, so that the user can review them first
    @router.post("/extract")
    def extract_from_files(request: ExtractFilesRequest) -> ExtractionResult:
        return _run(lambda: skill_extractor.extract(request.files))

    @router.post("/extract-github")
    def extract_from_github(request: ExtractGitHubRequest) -> ExtractionResult:
        files, problems = _run(lambda: fetch_files(request.url))
        if not files:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, "; ".join(problems[:3]))
        result = _run(lambda: skill_extractor.extract(files))
        result.problems = [*problems, *result.problems]
        return result

    @router.put("/{name}", status_code=status.HTTP_204_NO_CONTENT)
    def save_skill(name: SkillName, skill: SkillUpdate):
        skill_store.save(name, skill)

    @router.put("/{name}/status", status_code=status.HTTP_204_NO_CONTENT)
    def update_status(name: SkillName, update: SkillStatus):
        if not skill_store.set_enabled(name, update.enabled):
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    @router.delete("/{name}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_skill(name: SkillName):
        if not skill_store.delete(name):
            raise HTTPException(status.HTTP_404_NOT_FOUND)

    return router
