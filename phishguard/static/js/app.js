const navToggle = document.querySelector(".nav-toggle");
const primaryNavigation = document.querySelector("#primary-navigation");

if (navToggle && primaryNavigation) {
  navToggle.addEventListener("click", () => {
    const expanded = navToggle.getAttribute("aria-expanded") === "true";
    navToggle.setAttribute("aria-expanded", String(!expanded));
    navToggle.setAttribute("aria-label", expanded ? "Open navigation" : "Close navigation");
    primaryNavigation.classList.toggle("navigation-open", !expanded);
  });

  primaryNavigation.addEventListener("click", (event) => {
    if (event.target instanceof HTMLAnchorElement) {
      navToggle.setAttribute("aria-expanded", "false");
      navToggle.setAttribute("aria-label", "Open navigation");
      primaryNavigation.classList.remove("navigation-open");
    }
  });
}

const scanForm = document.querySelector("#scan-form");
if (scanForm) {
  const scanButton = document.querySelector("#scan-button");
  const scanStatus = document.querySelector("#scan-status");
  const resultCard = document.querySelector("#scan-result");
  const riskTitle = document.querySelector("#risk-title");
  const riskScore = document.querySelector("#risk-score");
  const scannedUrl = document.querySelector("#scanned-url");
  const riskReasons = document.querySelector("#risk-reasons");

  const riskLabels = {
    safe: "No common signals found",
    suspicious: "Suspicious signals found",
    "high-risk": "High risk indicators found",
  };

  scanForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const url = new FormData(scanForm).get("url");
    scanButton.disabled = true;
    scanStatus.textContent = "Checking URL…";
    resultCard.hidden = true;

    try {
      const response = await fetch("/api/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "The URL could not be checked.");
      }

      riskTitle.textContent = riskLabels[data.risk_level] || "Assessment complete";
      riskScore.textContent = `${data.score}/100`;
      riskScore.setAttribute("aria-label", `Risk score ${data.score} out of 100`);
      scannedUrl.textContent = data.url;
      riskReasons.replaceChildren();
      for (const reason of data.reasons) {
        const item = document.createElement("li");
        item.textContent = reason;
        riskReasons.append(item);
      }
      resultCard.className = `result-panel risk-${data.risk_level}`;
      resultCard.hidden = false;
      scanStatus.textContent = "Check complete. This is a heuristic assessment.";
    } catch (error) {
      scanStatus.textContent = error.message || "Unable to check this URL. Try again.";
    } finally {
      scanButton.disabled = false;
    }
  });
}
