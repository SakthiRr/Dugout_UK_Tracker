
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class CinemaVenue:
    source_venue_id: str
    name: str
    city: Optional[str] = None
    postcode: Optional[str] = None
    address: Optional[str] = None


@dataclass
class MovieShow:
    source_screening_id: str
    source_venue_id: str
    movie_title: str
    screening_date: str
    start_time: str
    screen_name: Optional[str] = None
    format: Optional[str] = None
    language: Optional[str] = None
    booking_url: Optional[str] = None

    # Original metadata supplied by the cinema operator.
    source_film_id: Optional[str] = None
    source_movie_title: Optional[str] = None


@dataclass
class CollectionResult:
    operator_code: str
    success: bool
    venues: list
    screenings: list
    errors: list


class CinemaCollector(ABC):

    operator_code = None

    @abstractmethod
    def discover_venues(self):
        """Discover cinemas operated by this chain."""
        raise NotImplementedError

    @abstractmethod
    def discover_showtimes(
        self,
        movie_title,
        start_date,
        end_date,
        aliases=None,
    ):
        """Find screenings matching a movie title or its registered aliases."""
        raise NotImplementedError

    def collect(
        self,
        movie_title,
        start_date,
        end_date,
        aliases=None,
    ):
        result = CollectionResult(
            operator_code=self.operator_code,
            success=False,
            venues=[],
            screenings=[],
            errors=[],
        )

        try:
            result.venues = self.discover_venues()
            result.screenings = self.discover_showtimes(
                movie_title,
                start_date,
                end_date,
                aliases=aliases or [],
            )
            result.success = True

        except Exception as exc:
            result.errors.append(str(exc))

        return result
