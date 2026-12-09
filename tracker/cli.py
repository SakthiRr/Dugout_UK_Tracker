
import argparse
import sys
from datetime import date

from tracker.database import Database
from tracker.movies import MovieManager
from tracker.collector_runner import CollectorRunner


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(
            "Date must use YYYY-MM-DD format."
        )


def build_parser():
    parser = argparse.ArgumentParser(
        description="Universal UK Cinema Tracker"
    )

    parser.add_argument(
        "--database",
        help="Optional SQLite database file path.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "init",
        help="Initialise the tracker database.",
    )

    subparsers.add_parser(
        "operators",
        help="List operators and available collectors.",
    )

    add_movie = subparsers.add_parser(
        "add-movie",
        help="Register a movie.",
    )
    add_movie.add_argument("--title", required=True)
    add_movie.add_argument("--release-date", type=valid_date)
    add_movie.add_argument(
        "--alias",
        action="append",
        default=[],
        help="Add an alternative movie title. Repeat if needed.",
    )

    subparsers.add_parser(
        "movies",
        help="List registered movies.",
    )

    run = subparsers.add_parser(
        "run",
        help="Manually discover a movie's showtimes.",
    )
    run.add_argument("--operator", required=True)
    run.add_argument("--movie", required=True)
    run.add_argument("--start-date", required=True, type=valid_date)
    run.add_argument("--end-date", required=True, type=valid_date)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    database = Database(args.database) if args.database else Database()
    database.initialise()

    if args.command == "init":
        print("Tracker database initialised.")
        print(f"Database: {database.db_path}")
        return 0

    if args.command == "operators":
        runner = CollectorRunner(database)

        print("Cinema operators:")
        for operator in database.get_operators():
            available = (
                "collector available"
                if runner.registry.is_registered(operator["code"])
                else "collector not yet implemented"
            )
            print(
                f"- {operator['name']} ({operator['code']}): "
                f"{available}"
            )

        return 0

    movie_manager = MovieManager(database)

    if args.command == "add-movie":
        matches = movie_manager.find_exact_matches(args.title)

        if matches:
            print("This movie title is already registered.")
            for movie in matches:
                print(
                    f"ID: {movie['id']} - "
                    f"{movie['canonical_title']}"
                )
            return 1

        movie_id = movie_manager.add_movie(
            title=args.title,
            release_date=args.release_date,
            aliases=args.alias,
        )

        print("Movie registered successfully.")
        print(f"Movie ID: {movie_id}")
        print(f"Title: {args.title}")
        return 0

    if args.command == "movies":
        movies = movie_manager.list_movies()

        if not movies:
            print("No movies registered yet.")
            return 0

        print("Registered movies:")
        for movie in movies:
            print(
                f"ID: {movie['id']} | "
                f"{movie['canonical_title']} | "
                f"Release: {movie['release_date'] or 'Not set'}"
            )

        return 0

    if args.command == "run":
        if date.fromisoformat(args.end_date) < date.fromisoformat(
            args.start_date
        ):
            parser.error("End date cannot be before start date.")

        matches = movie_manager.find_exact_matches(args.movie)

        if not matches:
            print(
                f"Movie not found: {args.movie}\n"
                "Register it first using the add-movie command."
            )
            suggestions = movie_manager.suggest_similar_movies(
                args.movie
            )
            if suggestions:
                print("Possible matches:")
                for movie in suggestions:
                    print(f"- {movie['canonical_title']}")
            return 1

        if len(matches) > 1:
            print("Multiple movies match this title.")
            for movie in matches:
                print(
                    f"ID: {movie['id']} - "
                    f"{movie['canonical_title']} "
                    f"({movie['release_date'] or 'Release date unknown'})"
                )
            print("Use a unique movie alias or title.")
            return 1

        movie = matches[0]
        runner = CollectorRunner(database)

        try:
            result = runner.run_operator(
                operator_code=args.operator,
                movie_id=movie["id"],
                start_date=args.start_date,
                end_date=args.end_date,
            )
        except KeyError:
            print(
                f"No collector is currently available for "
                f"'{args.operator}'."
            )
            return 1
        except Exception as error:
            print(f"Tracking run failed: {error}")
            return 1

        print("\nTracking run finished.")
        print(f"Run ID: {result['run_id']}")
        print(f"Operator: {result['operator']}")
        print(f"Status: {result['status']}")
        print(f"Venues processed: {result['venues_processed']}")
        print(f"New screenings: {result['screenings_added']}")

        if result["errors"]:
            print("Errors:")
            for error in result["errors"]:
                print(f"- {error}")

        if result["status"] in ("completed", "partial"):
            return 0

        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
