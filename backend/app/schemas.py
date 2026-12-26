from typing import Literal

from pydantic import BaseModel, Field, model_validator

Resolution = Literal['144', '240', '360', '480', '720', '1080', '1440', '2160', 'native']


class DownloadDirectoryRequest(BaseModel):
    download_directory: str = Field(min_length=1, max_length=4096)


class CreateJobRequest(BaseModel):
    url: str = Field(min_length=1, max_length=4096)
    platform: Literal['YouTube', 'Instagram', 'Facebook', 'TikTok']
    format: Literal['mp4', 'mp3']
    resolution: Resolution | None = None

    @model_validator(mode='after')
    def validate_resolution(self):
        if self.format == 'mp4' and self.resolution is None:
            self.resolution = 'native'
        if self.format == 'mp3' and self.resolution is not None:
            raise ValueError('Resolution can only be set for MP4 video.')
        return self


class JobResponse(BaseModel):
    id: str
    url: str
    platform: str
    format: str
    resolution: str | None = None
    status: str
    progress: dict
    result_available: bool
    filename: str | None = None
    error: str | None = None
    created_at: str
    updated_at: str
    finished_at: str | None = None
    expires_at: str | None = None
