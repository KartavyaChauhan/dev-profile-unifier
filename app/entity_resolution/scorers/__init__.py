"""Default scorer registry."""

from app.entity_resolution.scorers.base import ProfileScorer
from app.entity_resolution.scorers.bio import BioScorer
from app.entity_resolution.scorers.company import CompanyScorer
from app.entity_resolution.scorers.display_name import DisplayNameScorer
from app.entity_resolution.scorers.github_link import GitHubLinkScorer
from app.entity_resolution.scorers.location import LocationScorer
from app.entity_resolution.scorers.tech_stack import TechStackScorer
from app.entity_resolution.scorers.username import UsernameScorer
from app.entity_resolution.scorers.website import WebsiteScorer


def default_scorers() -> list[ProfileScorer]:
    """Return scorer instances in a deterministic evaluation order."""

    return [
        GitHubLinkScorer(),
        WebsiteScorer(),
        UsernameScorer(),
        DisplayNameScorer(),
        LocationScorer(),
        CompanyScorer(),
        BioScorer(),
        TechStackScorer(),
    ]


__all__ = ["ProfileScorer", "default_scorers"]
