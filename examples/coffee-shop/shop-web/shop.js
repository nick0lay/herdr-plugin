// Shared by the shop page and the admin panel.
const API = "http://localhost:8642";

const $ = (selector) => document.querySelector(selector);
const money = (amount) => amount.toFixed(2);
const drinkName = (drink) => (drink[0].toUpperCase() + drink.slice(1)).replaceAll("-", " ");

// Create an element: el("td", "text") or el("li", child, child)
function el(tag, ...children) {
  const element = document.createElement(tag);
  element.append(...children);
  return element;
}

// Returns { ok, status, body }. Throws when the API can't be reached.
async function call(path, options = {}) {
  const response = await fetch(API + path, { signal: AbortSignal.timeout(5000), ...options });
  return { ok: response.ok, status: response.status, body: await response.json() };
}
