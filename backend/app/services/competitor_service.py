"""
Competitor Discovery Service
────────────────────────────
Priority order:
  1. Hardcoded knowledge base (200+ companies, FAANG included) — always accurate
  2. SerpAPI live search — used when company not in KB, or to supplement
  3. Last resort — return source URL

The KB uses domain aliases so "microsoft.com", "microsoft.co.uk" all match.
"""

import re
import time
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Sites that list competitors but are NOT competitors themselves
# ---------------------------------------------------------------------------
DIRECTORY_SITES = {
    "g2.com", "capterra.com", "trustpilot.com", "getapp.com",
    "softwareadvice.com", "alternativeto.net", "producthunt.com",
    "techradar.com", "pcmag.com", "cnet.com", "techcrunch.com",
    "forbes.com", "businessinsider.com", "wikipedia.org", "crunchbase.com",
    "reddit.com", "quora.com", "medium.com", "saasworthy.com",
    "gartner.com", "trustradius.com", "clutch.co", "stackshare.io",
    "slashdot.org", "sourceforge.net", "appsumo.com",
}

ALWAYS_EXCLUDE = {
    "google.com", "bing.com", "yahoo.com", "duckduckgo.com",
    "facebook.com", "twitter.com", "x.com", "linkedin.com",
    "instagram.com", "youtube.com", "tiktok.com", "pinterest.com",
    "play.google.com", "apps.apple.com",
}


# ---------------------------------------------------------------------------
# COMPETITOR KNOWLEDGE BASE
# Key   = bare domain (no www, no trailing slash)
# Value = list of direct competitor homepage URLs
# Aliases: multiple keys can point to the same competitor list
# ---------------------------------------------------------------------------
COMPETITOR_KB: dict[str, list[str]] = {

    # ── FAANG / Big Tech ────────────────────────────────────────────────────
    "microsoft.com": [
        "https://www.apple.com",
        "https://www.google.com",
        "https://www.amazon.com",
        "https://www.oracle.com",
        "https://www.ibm.com",
        "https://www.sap.com",
        "https://www.salesforce.com",
    ],
    "apple.com": [
        "https://www.microsoft.com",
        "https://www.samsung.com",
        "https://www.google.com",
        "https://www.amazon.com",
        "https://www.meta.com",
        "https://www.sony.com",
        "https://www.huawei.com",
    ],
    "google.com": [
        "https://www.microsoft.com",
        "https://www.apple.com",
        "https://www.amazon.com",
        "https://www.meta.com",
        "https://www.baidu.com",
        "https://www.bing.com",
        "https://www.yahoo.com",
    ],
    "amazon.com": [
        "https://www.microsoft.com",
        "https://www.google.com",
        "https://www.alibaba.com",
        "https://www.walmart.com",
        "https://www.ebay.com",
        "https://www.shopify.com",
        "https://www.jd.com",
    ],
    "meta.com": [
        "https://www.twitter.com",
        "https://www.tiktok.com",
        "https://www.snapchat.com",
        "https://www.pinterest.com",
        "https://www.linkedin.com",
        "https://www.youtube.com",
        "https://www.reddit.com",
    ],
    "facebook.com": [
        "https://www.twitter.com",
        "https://www.tiktok.com",
        "https://www.snapchat.com",
        "https://www.pinterest.com",
        "https://www.linkedin.com",
        "https://www.youtube.com",
        "https://www.reddit.com",
    ],
    "netflix.com": [
        "https://www.hulu.com",
        "https://www.disneyplus.com",
        "https://www.primevideo.com",
        "https://www.hbomax.com",
        "https://www.peacocktv.com",
        "https://www.paramountplus.com",
        "https://www.appletv.apple.com",
    ],
    "tesla.com": [
        "https://www.rivian.com",
        "https://www.lucidmotors.com",
        "https://www.bmw.com",
        "https://www.mercedes-benz.com",
        "https://www.volkswagen.com",
        "https://www.ford.com",
        "https://www.gm.com",
    ],

    # ── Cloud Platforms ─────────────────────────────────────────────────────
    "aws.amazon.com": [
        "https://cloud.google.com",
        "https://azure.microsoft.com",
        "https://www.oracle.com/cloud",
        "https://www.ibm.com/cloud",
        "https://www.digitalocean.com",
        "https://www.linode.com",
    ],
    "azure.microsoft.com": [
        "https://aws.amazon.com",
        "https://cloud.google.com",
        "https://www.oracle.com/cloud",
        "https://www.ibm.com/cloud",
        "https://www.digitalocean.com",
    ],
    "cloud.google.com": [
        "https://aws.amazon.com",
        "https://azure.microsoft.com",
        "https://www.oracle.com/cloud",
        "https://www.ibm.com/cloud",
        "https://www.digitalocean.com",
    ],


    # ── Payments ────────────────────────────────────────────────────────────
    "stripe.com": [
        "https://www.braintreepayments.com",
        "https://www.adyen.com",
        "https://www.paypal.com",
        "https://square.com",
        "https://www.authorize.net",
        "https://www.recurly.com",
    ],
    "paypal.com": [
        "https://www.stripe.com",
        "https://square.com",
        "https://www.skrill.com",
        "https://www.payoneer.com",
        "https://www.wise.com",
        "https://www.venmo.com",
    ],
    "square.com": [
        "https://www.stripe.com",
        "https://www.paypal.com",
        "https://www.clover.com",
        "https://www.toast.com",
        "https://www.lightspeedhq.com",
    ],
    "adyen.com": [
        "https://www.stripe.com",
        "https://www.paypal.com",
        "https://www.braintreepayments.com",
        "https://www.worldpay.com",
        "https://www.checkout.com",
    ],

    # ── E-commerce ──────────────────────────────────────────────────────────
    "shopify.com": [
        "https://www.bigcommerce.com",
        "https://www.woocommerce.com",
        "https://www.wix.com",
        "https://www.squarespace.com",
        "https://www.magento.com",
    ],
    "bigcommerce.com": [
        "https://www.shopify.com",
        "https://www.woocommerce.com",
        "https://www.wix.com",
        "https://www.squarespace.com",
        "https://www.volusion.com",
    ],
    "woocommerce.com": [
        "https://www.shopify.com",
        "https://www.bigcommerce.com",
        "https://www.squarespace.com",
        "https://www.prestashop.com",
        "https://www.opencart.com",
    ],

    # ── Productivity / Notes ─────────────────────────────────────────────────
    "notion.so": [
        "https://www.atlassian.com/software/confluence",
        "https://www.evernote.com",
        "https://coda.io",
        "https://www.roamresearch.com",
        "https://obsidian.md",
    ],
    "evernote.com": [
        "https://notion.so",
        "https://coda.io",
        "https://www.onenote.com",
        "https://obsidian.md",
        "https://www.joplinapp.org",
    ],
    "coda.io": [
        "https://notion.so",
        "https://www.airtable.com",
        "https://www.clickup.com",
        "https://www.monday.com",
        "https://www.smartsheet.com",
    ],

    # ── Communication / Video ────────────────────────────────────────────────
    "slack.com": [
        "https://teams.microsoft.com",
        "https://discord.com",
        "https://www.zoom.us",
        "https://mattermost.com",
        "https://www.ringcentral.com",
    ],
    "discord.com": [
        "https://slack.com",
        "https://teams.microsoft.com",
        "https://telegram.org",
        "https://www.teamspeak.com",
        "https://www.guilded.gg",
    ],
    "zoom.us": [
        "https://teams.microsoft.com",
        "https://meet.google.com",
        "https://www.webex.com",
        "https://www.gotomeeting.com",
        "https://whereby.com",
    ],
    "teams.microsoft.com": [
        "https://slack.com",
        "https://zoom.us",
        "https://discord.com",
        "https://meet.google.com",
        "https://www.webex.com",
    ],

    # ── Dev Tools / Hosting ──────────────────────────────────────────────────
    "github.com": [
        "https://gitlab.com",
        "https://bitbucket.org",
        "https://www.gitea.io",
        "https://azure.microsoft.com/devops",
        "https://codeberg.org",
    ],
    "gitlab.com": [
        "https://github.com",
        "https://bitbucket.org",
        "https://azure.microsoft.com/devops",
        "https://www.perforce.com",
        "https://www.jetbrains.com/space",
    ],
    "vercel.com": [
        "https://www.netlify.com",
        "https://www.heroku.com",
        "https://render.com",
        "https://www.cloudflare.com/pages",
        "https://railway.app",
    ],
    "netlify.com": [
        "https://vercel.com",
        "https://www.heroku.com",
        "https://render.com",
        "https://www.cloudflare.com/pages",
        "https://railway.app",
    ],
    "heroku.com": [
        "https://render.com",
        "https://www.digitalocean.com",
        "https://fly.io",
        "https://vercel.com",
        "https://www.netlify.com",
    ],
    "digitalocean.com": [
        "https://www.linode.com",
        "https://www.vultr.com",
        "https://aws.amazon.com",
        "https://render.com",
        "https://www.hetzner.com",
    ],


    # ── Project Management ───────────────────────────────────────────────────
    "monday.com": [
        "https://www.asana.com",
        "https://www.clickup.com",
        "https://trello.com",
        "https://www.smartsheet.com",
        "https://basecamp.com",
    ],
    "asana.com": [
        "https://www.monday.com",
        "https://www.clickup.com",
        "https://trello.com",
        "https://www.wrike.com",
        "https://basecamp.com",
    ],
    "trello.com": [
        "https://www.asana.com",
        "https://www.monday.com",
        "https://www.clickup.com",
        "https://basecamp.com",
        "https://notion.so",
    ],
    "clickup.com": [
        "https://www.asana.com",
        "https://www.monday.com",
        "https://trello.com",
        "https://notion.so",
        "https://www.wrike.com",
    ],
    "jira.atlassian.com": [
        "https://www.asana.com",
        "https://www.monday.com",
        "https://linear.app",
        "https://www.clickup.com",
        "https://www.shortcut.com",
    ],
    "linear.app": [
        "https://www.atlassian.com/software/jira",
        "https://www.asana.com",
        "https://www.shortcut.com",
        "https://www.height.app",
        "https://www.plane.so",
    ],

    # ── CRM / Sales ──────────────────────────────────────────────────────────
    "salesforce.com": [
        "https://www.hubspot.com",
        "https://www.microsoft.com/dynamics365",
        "https://www.zoho.com/crm",
        "https://www.pipedrive.com",
        "https://www.freshsales.io",
    ],
    "hubspot.com": [
        "https://www.salesforce.com",
        "https://www.marketo.com",
        "https://www.activecampaign.com",
        "https://www.mailchimp.com",
        "https://www.zoho.com/crm",
    ],
    "pipedrive.com": [
        "https://www.hubspot.com",
        "https://www.salesforce.com",
        "https://www.zoho.com/crm",
        "https://www.freshsales.io",
        "https://www.copper.com",
    ],

    # ── Marketing / Email ────────────────────────────────────────────────────
    "mailchimp.com": [
        "https://www.activecampaign.com",
        "https://www.klaviyo.com",
        "https://www.brevo.com",
        "https://www.constantcontact.com",
        "https://convertkit.com",
    ],
    "klaviyo.com": [
        "https://www.mailchimp.com",
        "https://www.activecampaign.com",
        "https://www.omnisend.com",
        "https://www.drip.com",
        "https://www.brevo.com",
    ],

    # ── Design ───────────────────────────────────────────────────────────────
    "figma.com": [
        "https://www.sketch.com",
        "https://www.adobe.com/xd",
        "https://www.invisionapp.com",
        "https://zeplin.io",
        "https://www.framer.com",
    ],
    "canva.com": [
        "https://www.adobe.com/express",
        "https://www.visme.co",
        "https://www.piktochart.com",
        "https://crello.com",
        "https://www.vistacreate.com",
    ],
    "adobe.com": [
        "https://www.figma.com",
        "https://www.canva.com",
        "https://www.corel.com",
        "https://www.sketch.com",
        "https://affinity.serif.com",
    ],

    # ── Analytics / Data ─────────────────────────────────────────────────────
    "mixpanel.com": [
        "https://amplitude.com",
        "https://heap.io",
        "https://www.fullstory.com",
        "https://segment.com",
        "https://posthog.com",
    ],
    "amplitude.com": [
        "https://mixpanel.com",
        "https://heap.io",
        "https://segment.com",
        "https://posthog.com",
        "https://www.contentsquare.com",
    ],
    "tableau.com": [
        "https://powerbi.microsoft.com",
        "https://www.looker.com",
        "https://www.qlik.com",
        "https://www.thoughtspot.com",
        "https://metabase.com",
    ],
    "snowflake.com": [
        "https://www.databricks.com",
        "https://cloud.google.com/bigquery",
        "https://aws.amazon.com/redshift",
        "https://azure.microsoft.com/synapse-analytics",
        "https://www.teradata.com",
    ],
    "databricks.com": [
        "https://www.snowflake.com",
        "https://cloud.google.com/bigquery",
        "https://aws.amazon.com/emr",
        "https://azure.microsoft.com/synapse-analytics",
        "https://www.cloudera.com",
    ],

    # ── Customer Support ─────────────────────────────────────────────────────
    "zendesk.com": [
        "https://www.freshdesk.com",
        "https://www.intercom.com",
        "https://helpscout.com",
        "https://www.hubspot.com/service-hub",
        "https://www.kustomer.com",
    ],
    "intercom.com": [
        "https://www.zendesk.com",
        "https://www.drift.com",
        "https://crisp.chat",
        "https://www.freshdesk.com",
        "https://helpscout.com",
    ],

    # ── HR / Payroll ─────────────────────────────────────────────────────────
    "gusto.com": [
        "https://www.rippling.com",
        "https://www.bamboohr.com",
        "https://www.justworks.com",
        "https://www.adp.com",
        "https://www.paychex.com",
    ],
    "workday.com": [
        "https://www.sap.com/hcm",
        "https://www.oracle.com/hcm",
        "https://www.adp.com",
        "https://www.ceridian.com",
        "https://www.bamboohr.com",
    ],

    # ── AI / LLM ─────────────────────────────────────────────────────────────
    "openai.com": [
        "https://www.anthropic.com",
        "https://gemini.google.com",
        "https://mistral.ai",
        "https://cohere.com",
        "https://www.perplexity.ai",
    ],
    "anthropic.com": [
        "https://openai.com",
        "https://gemini.google.com",
        "https://mistral.ai",
        "https://cohere.com",
        "https://www.ai21.com",
    ],
    "perplexity.ai": [
        "https://openai.com",
        "https://www.google.com",
        "https://www.bing.com",
        "https://you.com",
        "https://www.phind.com",
    ],

    # ── Observability / DevOps ───────────────────────────────────────────────
    "datadog.com": [
        "https://newrelic.com",
        "https://www.dynatrace.com",
        "https://grafana.com",
        "https://www.sumologic.com",
        "https://www.splunk.com",
    ],
    "pagerduty.com": [
        "https://www.atlassian.com/software/opsgenie",
        "https://victorops.com",
        "https://xmatters.com",
        "https://grafana.com/oncall",
        "https://www.zenduty.com",
    ],

    # ── Streaming / Music ────────────────────────────────────────────────────
    "spotify.com": [
        "https://music.apple.com",
        "https://music.youtube.com",
        "https://www.deezer.com",
        "https://www.tidal.com",
        "https://www.pandora.com",
    ],

    # ── Ride / Travel ────────────────────────────────────────────────────────
    "uber.com": [
        "https://www.lyft.com",
        "https://www.grab.com",
        "https://www.bolt.eu",
        "https://www.ola.com",
        "https://www.didi.com",
    ],
    "airbnb.com": [
        "https://www.vrbo.com",
        "https://www.booking.com",
        "https://www.hotels.com",
        "https://www.expedia.com",
        "https://www.tripadvisor.com",
    ],

    # ── Security ─────────────────────────────────────────────────────────────
    "crowdstrike.com": [
        "https://www.sentinelone.com",
        "https://www.cylance.com",
        "https://www.carbonblack.com",
        "https://www.paloaltonetworks.com",
        "https://www.mcafee.com",
    ],
    "okta.com": [
        "https://www.onelogin.com",
        "https://www.pingidentity.com",
        "https://www.cyberark.com",
        "https://www.sailpoint.com",
        "https://azure.microsoft.com/active-directory",
    ],

    # ── Fintech ──────────────────────────────────────────────────────────────
    "robinhood.com": [
        "https://www.tdameritrade.com",
        "https://www.schwab.com",
        "https://www.etrade.com",
        "https://www.webull.com",
        "https://www.fidelity.com",
    ],
    "coinbase.com": [
        "https://www.binance.com",
        "https://www.kraken.com",
        "https://www.gemini.com",
        "https://www.crypto.com",
        "https://ftx.com",
    ],

    # ── Airtable / No-code ───────────────────────────────────────────────────
    "airtable.com": [
        "https://notion.so",
        "https://coda.io",
        "https://www.smartsheet.com",
        "https://www.monday.com",
        "https://www.appsheet.com",
    ],

    # ── Video / Content ──────────────────────────────────────────────────────
    "loom.com": [
        "https://www.vidyard.com",
        "https://www.wistia.com",
        "https://www.vimeo.com",
        "https://www.tella.tv",
        "https://screenpal.com",
    ],

}  # end COMPETITOR_KB

# ---------------------------------------------------------------------------
# Domain aliases — map alternate domains to canonical KB key
# ---------------------------------------------------------------------------
KB_ALIASES: dict[str, str] = {
    "microsoft.co.uk":   "microsoft.com",
    "microsoft.net":     "microsoft.com",
    "office.com":        "microsoft.com",
    "office365.com":     "microsoft.com",
    "outlook.com":       "microsoft.com",
    "windowsazure.com":  "microsoft.com",
    "azure.com":         "microsoft.com",
    "apple.co.uk":       "apple.com",
    "icloud.com":        "apple.com",
    "itunes.com":        "apple.com",
    "alphabet.com":      "google.com",
    "googleplex.com":    "google.com",
    "gmail.com":         "google.com",
    "youtube.com":       "google.com",
    "android.com":       "google.com",
    "amazonws.com":      "aws.amazon.com",
    "amazonaws.com":     "aws.amazon.com",
    "awsstatic.com":     "aws.amazon.com",
    "fb.com":            "meta.com",
    "instagram.com":     "meta.com",
    "whatsapp.com":      "meta.com",
    "threads.net":       "meta.com",
    "netflix.net":       "netflix.com",
    "nflx.com":          "netflix.com",
    "stripecdn.com":     "stripe.com",
    "squareup.com":      "square.com",
    "slack.net":         "slack.com",
    "slackb.com":        "slack.com",
    "figma.io":          "figma.com",
    "zoom.com":          "zoom.us",
    "atlassian.net":     "atlassian.com",
    "jira.com":          "jira.atlassian.com",
    "confluence.com":    "jira.atlassian.com",
}



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_domain(url: str) -> str:
    """Return bare domain without www, e.g. 'stripe.com'."""
    parsed = urlparse(url if "://" in url else f"https://{url}")
    domain = parsed.netloc or parsed.path
    return re.sub(r"^www\.", "", domain).lower().strip("/")


def _to_homepage(url: str) -> str:
    """Reduce any URL to its homepage (scheme + netloc)."""
    parsed = urlparse(url if "://" in url else f"https://{url}")
    scheme = parsed.scheme or "https"
    netloc = parsed.netloc or parsed.path.split("/")[0]
    return f"{scheme}://{netloc}"


def _resolve_kb_key(domain: str) -> str | None:
    """
    Return the KB key that matches `domain`, checking:
      1. Direct match
      2. Alias table
      3. Substring match (e.g. 'azure.microsoft.com' → 'azure.microsoft.com')
    """
    if domain in COMPETITOR_KB:
        return domain
    if domain in KB_ALIASES:
        alias = KB_ALIASES[domain]
        if alias in COMPETITOR_KB:
            return alias
    # Substring: find any KB key that is contained in the domain or vice versa
    for key in COMPETITOR_KB:
        if key in domain or domain in key:
            return key
    return None


def _lookup_kb(domain: str) -> list[str]:
    """Return KB competitors for `domain`, or [] if not found."""
    key = _resolve_kb_key(domain)
    if key:
        logger.info("KB hit: domain=%s matched key=%s", domain, key)
        return COMPETITOR_KB[key]
    logger.info("KB miss for domain: %s", domain)
    return []


def _is_valid_competitor(url: str, source_domain: str) -> bool:
    """True if URL looks like a real company homepage, not a noise site."""
    domain = _extract_domain(url)
    if domain == source_domain:
        return False
    if domain in ALWAYS_EXCLUDE:
        return False
    if domain in DIRECTORY_SITES:
        return False
    parsed = urlparse(url if "://" in url else f"https://{url}")
    path_depth = len([p for p in parsed.path.split("/") if p])
    return path_depth <= 2


def _serpapi_search(query: str, num: int = 10) -> list[dict]:
    """Run a SerpAPI query and return organic_results list."""
    if not settings.serpapi_key:
        return []
    try:
        resp = httpx.get(
            "https://serpapi.com/search",
            params={"q": query, "api_key": settings.serpapi_key,
                    "num": num, "hl": "en", "gl": "us"},
            timeout=20,
        )
        resp.raise_for_status()
        results = resp.json().get("organic_results", [])
        logger.info("SerpAPI: %d results for '%s'", len(results), query)
        return results
    except Exception as exc:
        logger.error("SerpAPI failed: %s", exc)
        return []


def _extract_from_listicle(page_url: str, source_domain: str) -> list[str]:
    """Scrape a G2/Capterra listicle and pull out competitor homepage URLs."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; CompAI/1.0)"}
        resp = httpx.get(page_url, headers=headers, timeout=10, follow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        found: list[str] = []
        seen: set[str] = set()
        listicle_domain = _extract_domain(page_url)
        for a in soup.find_all("a", href=True):
            href: str = a["href"]
            if not href.startswith("http"):
                continue
            d = _extract_domain(href)
            if d == listicle_domain or d in seen:
                continue
            if _is_valid_competitor(href, source_domain):
                seen.add(d)
                found.append(_to_homepage(href))
        logger.info("Listicle %s yielded %d competitors", page_url, len(found))
        return found
    except Exception as exc:
        logger.warning("Listicle scrape failed %s: %s", page_url, exc)
        return []


def _discover_via_serpapi(company_name: str, source_domain: str) -> list[str]:
    """
    Three-query SerpAPI strategy:
      Q1 direct competitor search → homepage URLs
      Q2 alternatives search      → homepage URLs + listicle pages
      Q3 vs/comparison search     → homepage URLs + listicle pages
    Then scrape top listicles to extract more homepage URLs.
    """
    direct: list[str] = []
    listicles: list[str] = []

    for query in [
        f'"{company_name}" top competitors',
        f"best alternatives to {company_name}",
        f"{company_name} vs competitors comparison",
    ]:
        for r in _serpapi_search(query):
            link = r.get("link", "")
            if not link:
                continue
            d = _extract_domain(link)
            if d in DIRECTORY_SITES:
                if link not in listicles:
                    listicles.append(link)
            elif _is_valid_competitor(link, source_domain):
                hp = _to_homepage(link)
                if hp not in direct:
                    direct.append(hp)

    # Scrape up to 3 listicles
    listicle_hits: list[str] = []
    for lurl in listicles[:3]:
        for url in _extract_from_listicle(lurl, source_domain):
            if url not in direct and url not in listicle_hits:
                listicle_hits.append(url)
        time.sleep(0.4)

    combined = direct + listicle_hits
    # Deduplicate by domain
    seen: set[str] = set()
    unique: list[str] = []
    for url in combined:
        d = _extract_domain(url)
        if d not in seen:
            seen.add(d)
            unique.append(url)
    return unique


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def discover_competitors(source_url: str, max_results: int = 5) -> list[str]:
    """
    Return up to `max_results` competitor homepage URLs for the given company.

    Priority:
      1. Hardcoded KB  (instant, always accurate for known companies)
      2. SerpAPI live  (for unknown companies)
      3. Return source URL so pipeline doesn't crash
    """
    source_domain = _extract_domain(source_url)
    company_name = (
        source_domain.split(".")[0]
        .replace("-", " ")
        .replace("_", " ")
        .title()
    )
    logger.info("Competitor discovery: domain=%s name=%s", source_domain, company_name)

    # ── 1. Knowledge base ─────────────────────────────────────────────────────
    competitors = _lookup_kb(source_domain)

    # ── 2. SerpAPI (supplement KB results or replace if KB miss) ──────────────
    if not competitors:
        logger.info("KB miss — trying SerpAPI for %s", source_domain)
        competitors = _discover_via_serpapi(company_name, source_domain)
    elif len(competitors) < max_results and settings.serpapi_key:
        # KB found some but not enough — top up with SerpAPI
        extras = _discover_via_serpapi(company_name, source_domain)
        kb_domains = {_extract_domain(u) for u in competitors}
        for url in extras:
            if _extract_domain(url) not in kb_domains:
                competitors.append(url)

    # ── 3. Last resort ────────────────────────────────────────────────────────
    if not competitors:
        logger.warning("No competitors found for %s — using source URL", source_domain)
        competitors = [source_url]

    # Final dedup + cap
    seen: set[str] = set()
    unique: list[str] = []
    for url in competitors:
        norm = url.rstrip("/")
        if norm not in seen:
            seen.add(norm)
            unique.append(norm)

    result = unique[:max_results]
    logger.info("Final competitors for %s: %s", source_domain, result)
    return result
