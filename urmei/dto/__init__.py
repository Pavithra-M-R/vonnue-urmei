from dataclasses import dataclass, field


@dataclass
class CreateSMCReqDto:
	title: str
	campaign_id: str
	influencer_email: str
	videos: list[str] = field(default_factory=list)
	images: list[str] = field(default_factory=list)
	description: str | None = None
	hashtag: str | None = None


@dataclass
class UpdateSMCReqDto:
	title: str
	smc_name: str
	influencer_email: str
	videos: list[str] = field(default_factory=list)
	images: list[str] = field(default_factory=list)
	description: str | None = None
	hashtag: str | None = None


@dataclass
class InfluencerProfileData:
	name: str
	full_name: str | None
	username: str | None
	email: str
	phone: str | None
	dob: str | None
	image: str | None


@dataclass
class GetInfluencerProfileResDto:
	success: bool
	data: InfluencerProfileData | None = None
	message: str | None = None


@dataclass
class UpdateInfluencerProfileReqDto:
	full_name: str | None = None
	phone: str | None = None
	dob: str | None = None
	image: str | None = None


@dataclass
class UpdateInfluencerProfileResDto:
	success: bool
	data: InfluencerProfileData | None = None
	message: str | None = None
