import requests
from bs4 import BeautifulSoup
import urllib.parse
import re

SEGMENTS = [
#     {
#         "key": "contest-name",
#         "name": "Contest name",
#         "url": "https://toph.co/c/{contest-url}/standings"
#     }
]


def fetch_standings(segment_key: str):
    """Fetch standings for a segment using its hardcoded URL."""
    print('Fetching for segment: ', segment_key)    
    seg = next((s for s in SEGMENTS if s["key"] == segment_key), None)
    if not seg:
        print(f"Unknown segment: {segment_key}")
        return {"problems": [], "participants": []}

    url = seg["url"]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    try:
        print(f"Fetching: {url}")
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'lxml')

        table = soup.find("div", class_="tablebox cstandings__tablebox")
        if not table:
            print("Standings table not found.")
            return {"problems": [], "participants": []}

        # Filling problem labels
        problem_labels = []
        thead = table.find('thead')
        if thead:
            problem_label = 'A'
            for th in thead.find_all('th')[3:]:
                problem_labels.append(problem_label)
                problem_label = chr(ord(problem_label) + 1)
            print('Problem labels done: ', problem_labels)

        tbody = table.find('tbody')
        if not tbody:
            print('tbody not found')
            return {"problems": problem_labels, "participants": []}

        # Extracting participant data
        participants = []
        for row in tbody.find_all('tr', id=True):
            tds = row.find_all('td', recursive=False)
            if len(tds) < 4:
                continue

            # Extracting participant name
            inner_div = tds[1].find("div").find("div")

            if inner_div:
                handle = inner_div.contents[0].strip()
            else:
                handle = "unknown"

            # Extracting solved problems
            solved = {}
            for i, td in enumerate(tds[3:]):
                if i >= len(problem_labels):
                    break
                label = problem_labels[i]

                # If the td contains '-perfect' class, then it's a solved problem
                td_classes = td.get('class', [])
                if '-perfect' in td_classes:
                    prob_id = label
                    a_tag = td.find('a')
                    if a_tag and 'href' in a_tag.attrs:
                        parsed = urllib.parse.urlparse(a_tag['href'])
                        qs = urllib.parse.parse_qs(parsed.query)
                        if 'problem' in qs:
                            prob_id = qs['problem'][0]
                    solved[label] = prob_id

            # Only add participants who have solved at least one problem
            if solved:
                participants.append({"handle": handle, "solved": solved})

        return {"problems": problem_labels, "participants": participants}

    except Exception as e:
        print(f"Error fetching standings: {e}")
        return {"problems": [], "participants": []}
