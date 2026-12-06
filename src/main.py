import datetime
import json
import os
import random
import smtplib
import sys
from collections import deque
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from dotenv import load_dotenv

from src.util.healthcheck import healthcheck
from src.util.logging import logger


class DrawError(ValueError):
    """The draw configuration or exclusions prevent a valid assignment."""


def parse_households(value: str) -> dict[str, int]:
    if not value.strip():
        return {}

    invalid_format = "HOUSEHOLDS must be a JSON list of groups of email addresses."
    try:
        groups = json.loads(value)
    except json.JSONDecodeError:
        raise DrawError(invalid_format) from None
    if not isinstance(groups, list):
        raise DrawError(invalid_format)

    household_by_email = {}
    for household, emails in enumerate(groups):
        if not isinstance(emails, list) or not emails:
            raise DrawError(invalid_format)
        for email in emails:
            if not isinstance(email, str) or not email.strip():
                raise DrawError(invalid_format)
            normalized_email = email.strip().casefold()
            if household_by_email.setdefault(normalized_email, household) != household:
                raise DrawError("HOUSEHOLDS lists an email in more than one household.")
    return household_by_email


def find_assignments(gifters, eligible_giftees):
    giftee_by_gifter = {}
    gifter_by_giftee = {}
    for gifter in gifters:
        pending_gifters = deque([gifter])
        previous_gifter = {}
        free_giftee = None

        # Follow existing assignments until a free giftee can end the chain.
        while pending_gifters and free_giftee is None:
            current_gifter = pending_gifters.popleft()
            for giftee in eligible_giftees[current_gifter]:
                if giftee in previous_gifter:
                    continue
                previous_gifter[giftee] = current_gifter
                owner = gifter_by_giftee.get(giftee)
                if owner is None:
                    free_giftee = giftee
                    break
                pending_gifters.append(owner)

        if free_giftee is None:
            raise DrawError(
                "No valid Secret Santa draw is possible with these exclusions."
            )

        # Reassign the chain in reverse to make room for the new gifter.
        giftee = free_giftee
        while giftee is not None:
            current_gifter = previous_gifter[giftee]
            previous_giftee = giftee_by_gifter.get(current_gifter)
            giftee_by_gifter[current_gifter] = giftee
            gifter_by_giftee[giftee] = current_gifter
            giftee = previous_giftee
    return giftee_by_gifter


def matcher(people, person_filter=None, *, household_by_email=None):
    household_by_email = household_by_email or {}
    emails = [person["Email"] for person in people]
    normalized_emails = [
        email.strip().casefold() if isinstance(email, str) else "" for email in emails
    ]
    households = [household_by_email.get(email) for email in normalized_emails]
    filters = (
        [person_filter] if isinstance(person_filter, dict) else person_filter or []
    )
    gifters = list(range(len(people)))
    giftees = gifters.copy()
    random.shuffle(gifters)
    random.shuffle(giftees)

    eligible_giftees = {
        gifter: [
            giftee
            for giftee in giftees
            if gifter != giftee
            and not (
                normalized_emails[gifter]
                and normalized_emails[gifter] == normalized_emails[giftee]
            )
            and (households[gifter] is None or households[gifter] != households[giftee])
            and not any(
                exclusions is not None
                and emails[giftee] in exclusions.get(emails[gifter], ())
                for exclusions in filters
            )
        ]
        for gifter in gifters
    }
    assignments = find_assignments(gifters, eligible_giftees)

    matches = []
    for gifter_index in gifters:
        gifter = people[gifter_index]
        giftee = people[assignments[gifter_index]]
        matches.append(
            {
                "Gifter": {
                    "Name": gifter["First Name"] + " " + gifter["Last Name"],
                    "Email": gifter["Email"],
                },
                "Giftee": {
                    "Name": giftee["First Name"] + " " + giftee["Last Name"],
                    "Gifts": [
                        giftee["Amazon link to Gift #1 ($30 max)"],
                        giftee["Amazon link to Gift #2 ($30 max)"],
                        giftee["Amazon link to Gift #3 ($30 max)"],
                    ],
                },
            }
        )
    return matches


def send_email(secret_santa, debug):
    sender_email = os.getenv("SMTP_SENDER_EMAIL")
    receiver_email = secret_santa["Gifter"]["Email"]
    password = os.getenv("SMTP_PASSWORD")
    message = MIMEMultipart("alternative")
    current_year = datetime.datetime.now(tz=ZoneInfo("America/Chicago")).year
    message["Subject"] = f"Your Secret Santa has arrived for {current_year}!"
    message["From"] = sender_email
    message["To"] = receiver_email

    logger.debug(
        f"Creating email with subject: {message['Subject']}, from: {message['From']}, and to: {message['To']}"
    )

    text = f"""
    Hello {secret_santa["Gifter"]["Name"]},
    You are shopping for {secret_santa["Giftee"]["Name"]}.
    Here are the gifts they requested.
    1. {secret_santa["Giftee"]["Gifts"][0]}
    2. {secret_santa["Giftee"]["Gifts"][1]}
    3. {secret_santa["Giftee"]["Gifts"][2]}
    Please let me know if you have any questions.
    Love,
    Jack
    """

    html = f"""\
    <html>
        <body>
            <p> Hello {secret_santa["Gifter"]["Name"]},<br>
                You are shopping for {secret_santa["Giftee"]["Name"]}.<br>
                Here are the gifts they requested.<br><br>
                1. <a href={secret_santa["Giftee"]["Gifts"][0]}>{secret_santa["Giftee"]["Gifts"][0]}</a><br>
                2. <a href={secret_santa["Giftee"]["Gifts"][1]}>{secret_santa["Giftee"]["Gifts"][1]}</a><br> 
                3. <a href={secret_santa["Giftee"]["Gifts"][2]}>{secret_santa["Giftee"]["Gifts"][2]}</a><br> 
                <br>
                Please let me know if you have any questions.<br>
                Love,<br>
                Jack
            </p>
        </body>
    </html>
    """
    logger.info(f"Sending email to {secret_santa['Gifter']['Name']} -> {message['To']}")
    if not debug:
        part1 = MIMEText(text, "plain")
        part2 = MIMEText(html, "html")
        message.attach(part1)
        message.attach(part2)
        with smtplib.SMTP(
            os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT"))
        ) as server:
            server.starttls()
            server.login(os.getenv("SMTP_USERNAME"), password)
            server.sendmail(sender_email, receiver_email, message.as_string())
    else:
        logger.info(text)


def writer(secret_santa, output_path):
    with output_path.open("w", encoding="utf-8") as convert_file:
        convert_file.write(json.dumps(secret_santa, indent=4))


def main():
    household_by_email = parse_households(os.getenv("HOUSEHOLDS", ""))
    interactive_mode: bool = os.getenv("INTERACTIVE_MODE", str(True)).lower() == "true"
    debug = True

    if not interactive_mode:
        logger.info("Running in non-interactive mode")
        debug: bool = os.getenv("DRY_RUN", str(True)).lower() == "true"
        csv_file = os.getenv("FILE_PATH", "secret_santa.csv")
        logger.info(f"CSV file path: {csv_file}")
        logger.info(f"Debug mode: {debug}")
    else:
        csv_file = input("Enter the full path to the CSV file: ")
        debug_question = input("Enable debug mode (Y/n): ")
        if debug_question.lower() == "no" or debug_question.lower() == "n":
            debug = False

    # Specify the column types for pandas.
    columns = {
        "First Name": str,
        "Last Name": str,
        "Email": str,
        "Amazon link to Gift #1 ($30 max)": str,
        "Amazon link to Gift #2 ($30 max)": str,
        "Amazon link to Gift #3 ($30 max)": str,
    }

    csv_path = Path(csv_file)
    people = pd.read_csv(csv_path, usecols=list(columns.keys()), dtype=columns).to_dict(
        orient="records"
    )

    secret_santa = matcher(people, household_by_email=household_by_email)
    writer(secret_santa, csv_path.with_name("secret-santa.json"))
    for i in range(len(secret_santa)):
        send_email(secret_santa[i], debug)


if __name__ == "__main__":
    load_dotenv()
    if len(sys.argv) > 1 and sys.argv[1] == "healthcheck":
        healthcheck()
    else:
        try:
            main()
        except DrawError as error:
            sys.exit(str(error))
