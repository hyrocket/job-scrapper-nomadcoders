# Nomadcoders_Flask졸업과제_2026-03-29

import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template_string, request, redirect, send_file
import csv

app = Flask("JobScrapper")

db = {}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# ---- 스크래퍼 ----

def scrape_bsj(keyword):
    jobs = []
    try:
        response = requests.get(
            f"https://berlinstartupjobs.com/skill-areas/{keyword}/",
            headers=HEADERS, timeout=10
        )
        soup = BeautifulSoup(response.text, "html.parser")
        for li in soup.find_all("li", class_="bjs-jlid"):
            title_tag = li.find("h4", class_="bjs-jlid__h")
            link_tag = title_tag.find("a") if title_tag else None
            company_tag = li.find("a", class_="bjs-jlid__b")
            jobs.append({
                "title": link_tag.text.strip() if link_tag else "N/A",
                "company": company_tag.text.strip() if company_tag else "N/A",
                "link": link_tag["href"] if link_tag else "#",
                "source": "Berlin Startup Jobs",
            })
    except Exception as e:
        print(f"[BSJ Error] {e}")
    return jobs


def scrape_wwr(keyword):
    jobs = []
    try:
        response = requests.get(
            f"https://weworkremotely.com/remote-jobs/search?utf8=%E2%9C%93&term={keyword}",
            headers=HEADERS, timeout=10
        )
        if response.status_code != 200:
            return jobs
        soup = BeautifulSoup(response.text, "html.parser")
        for section in soup.find_all("section", class_="jobs"):
            for li in section.find_all("li"):
                if "feature" in li.get("class", []) or "view-all" in li.get("class", []):
                    continue
                link_tag = li.find("a", href=True)
                if not link_tag:
                    continue
                title_tag = li.find("span", class_="title")
                company_tag = li.find("span", class_="company")
                href = link_tag["href"]
                jobs.append({
                    "title": title_tag.text.strip() if title_tag else "N/A",
                    "company": company_tag.text.strip() if company_tag else "N/A",
                    "link": f"https://weworkremotely.com{href}" if href.startswith("/") else href,
                    "source": "We Work Remotely",
                })
    except Exception as e:
        print(f"[WWR Error] {e}")
    return jobs


def scrape_web3(keyword):
    jobs = []
    try:
        response = requests.get(
            f"https://web3.career/{keyword}-jobs",
            headers=HEADERS, timeout=10
        )
        if response.status_code != 200:
            return jobs
        soup = BeautifulSoup(response.text, "html.parser")
        for row in soup.find_all("tr", attrs={"data-jobid": True}):
            title_tag = row.find("h2")
            company_tag = row.find("h3")
            link_tag = row.find("a", href=True)
            href = link_tag["href"] if link_tag else "#"
            jobs.append({
                "title": title_tag.text.strip() if title_tag else "N/A",
                "company": company_tag.text.strip() if company_tag else "N/A",
                "link": f"https://web3.career{href}" if href.startswith("/") else href,
                "source": "Web3 Career",
            })
    except Exception as e:
        print(f"[Web3 Error] {e}")
    return jobs


def save_to_file(keyword, jobs):
    filename = f"{keyword}.csv"
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "company", "link", "source"])
        writer.writeheader()
        writer.writerows(jobs)
    return filename


# ---- HTML 템플릿 (Pico CSS) ----

home_html = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Job Scrapper</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css"/>
  <style>
  body { display: flex; justify-content: center; align-items: center; min-height: 100vh; }
  .box { text-align: center; max-width: 500px; width: 100%; }
  p { color: var(--pico-muted-color); margin-bottom: 1.5rem; }
  form { display: flex; gap: 8px; }
  input[type="text"] { width: 300px; margin-bottom: 0; }
  button { width: auto; }
</style>
</head>
<body>
  <main class="box">
    <h1>🔍 Job Scrapper</h1>
    <p>Search jobs from 3 sites at once</p>
    <p>(berlinstartupjobs.com, weworkremotely.com , web3.career)</p>
    <form action="/search" method="get">
      <input type="text" name="keyword" placeholder="python, javascript ..." required/>
      <button type="submit">Search</button>
    </form>
  </main>
</body>
</html>
"""

search_html = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Results: {{ keyword }}</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css"/>
  <style>
    .top { display: flex; justify-content: space-between; align-items: center;
           flex-wrap: wrap; gap: 12px; margin-bottom: 2rem; }
    .tag { font-size: 0.72rem; font-weight: 700; padding: 2px 10px;
           border-radius: 999px; display: inline-block; }
    .bsj  { background:#dbeafe; color:#1e40af; }
    .wwr  { background:#dcfce7; color:#166534; }
    .web3 { background:#ede9fe; color:#5b21b6; }
  </style>
</head>
<body>
  <main class="container">
    <div class="top">
      <h2>Results for "{{ keyword }}" <small>({{ jobs|length }} jobs)</small></h2>
      <div>
        <a href="/" role="button" class="secondary outline">← New Search</a>
        &nbsp;
        <a href="/export?keyword={{ keyword }}" role="button">⬇ Export CSV</a>
      </div>
    </div>

    {% if jobs %}
    <figure>
      <table>
        <thead>
          <tr>
            <th>Source</th>
            <th>Title</th>
            <th>Company</th>
            <th>Link</th>
          </tr>
        </thead>
        <tbody>
          {% for job in jobs %}
          <tr>
            <td>
              {% if job.source == "Berlin Startup Jobs" %}
                <span class="tag bsj">Berlin Startup Jobs</span>
              {% elif job.source == "We Work Remotely" %}
                <span class="tag wwr">We Work Remotely</span>
              {% else %}
                <span class="tag web3">Web3 Career</span>
              {% endif %}
            </td>
            <td>{{ job.title }}</td>
            <td>{{ job.company }}</td>
            <td><a href="{{ job.link }}" target="_blank">View →</a></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </figure>
    {% else %}
    <p>😕 No results found for "<strong>{{ keyword }}</strong>"</p>
    {% endif %}
  </main>
</body>
</html>
"""

# ---- Flask 라우트 ----

@app.route("/")
def home():
    return render_template_string(home_html)

@app.route("/search")
def search():
    keyword = request.args.get("keyword", "").strip().lower()
    if not keyword:
        return redirect("/")
    if keyword not in db:
        bsj  = scrape_bsj(keyword)
        wwr  = scrape_wwr(keyword)
        web3 = scrape_web3(keyword)
        db[keyword] = bsj + wwr + web3
    return render_template_string(search_html, keyword=keyword, jobs=db[keyword])

@app.route("/export")
def export():
    keyword = request.args.get("keyword", "").strip().lower()
    if not keyword:
        return redirect("/")
    if keyword not in db:
        return redirect(f"/search?keyword={keyword}")
    filename = save_to_file(keyword, db[keyword])
    return send_file(filename, as_attachment=True)

app.run("0.0.0.0")
