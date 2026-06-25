const months = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

const money = new Intl.NumberFormat("en-GB", {
  style: "currency",
  currency: "GBP",
});

const monthSelect = document.querySelector("#month");
const lookupMonth = document.querySelector("#lookupMonth");
const shiftForm = document.querySelector("#shiftForm");
const saveMessage = document.querySelector("#saveMessage");

function fillMonths(select) {
  select.innerHTML = months.map((month) => `<option value="${month}">${month}</option>`).join("");
}

function formatHours(value) {
  return Number(value || 0).toFixed(2);
}

function setMessage(text, isError = false) {
  saveMessage.textContent = text;
  saveMessage.classList.toggle("error", isError);
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }
  return data;
}

function renderSummary(summary) {
  document.querySelector("#totalEarned").textContent = money.format(summary.total_earnings);
  document.querySelector("#totalHours").textContent = formatHours(summary.total_hours);
  document.querySelector("#currentMonth").textContent = summary.current_month;
  document.querySelector("#pay_per_hour").value = Number(summary.pay_per_hour).toFixed(2);

  const currentMonth = summary.current_month;
  monthSelect.value = currentMonth;
  lookupMonth.value = currentMonth;

  document.querySelector("#monthsTable").innerHTML = summary.months
    .map(
      (row) => `
        <tr>
          <td>${row.month}</td>
          <td>${formatHours(row.hours_worked)}</td>
          <td>${money.format(row.earnings)}</td>
        </tr>
      `
    )
    .join("");
}

function renderLookup(row) {
  document.querySelector("#lookupMonthName").textContent = row.month;
  document.querySelector("#lookupEarned").textContent = money.format(row.earnings);
  document.querySelector("#lookupHours").textContent = `${formatHours(row.hours_worked)} hours worked`;
}

async function loadSummary() {
  const summary = await requestJson("/api/summary");
  renderSummary(summary);
  const row = summary.months.find((item) => item.month === lookupMonth.value) || summary.months[0];
  renderLookup(row);
}

async function lookupSelectedMonth() {
  const row = await requestJson(`/api/month/${encodeURIComponent(lookupMonth.value)}`);
  renderLookup(row);
}

fillMonths(monthSelect);
fillMonths(lookupMonth);
loadSummary().catch((error) => setMessage(error.message, true));

document.querySelector("#refresh").addEventListener("click", () => {
  setMessage("");
  loadSummary().catch((error) => setMessage(error.message, true));
});

document.querySelector("#lookupButton").addEventListener("click", () => {
  lookupSelectedMonth().catch((error) => setMessage(error.message, true));
});

lookupMonth.addEventListener("change", () => {
  lookupSelectedMonth().catch((error) => setMessage(error.message, true));
});

shiftForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setMessage("Saving...");

  const formData = new FormData(shiftForm);
  const payload = Object.fromEntries(formData.entries());

  try {
    const result = await requestJson("/api/shifts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    renderSummary(result.totals);
    renderLookup(result.updated);
    lookupMonth.value = result.month;
    setMessage(
      `Saved ${formatHours(result.hours_added)} hours and ${money.format(result.earned)} for ${result.month}.`
    );
    shiftForm.reset();
    monthSelect.value = result.totals.current_month;
    document.querySelector("#break_minutes").value = 0;
    document.querySelector("#pay_per_hour").value = Number(result.totals.pay_per_hour).toFixed(2);
  } catch (error) {
    setMessage(error.message, true);
  }
});
