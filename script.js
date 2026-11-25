// This file builds the page from the comics saved in index.html.
// You normally don't need to change anything here.

// 1. Read the saved scrape from index.html
const DATA = JSON.parse(document.getElementById("comic-data").textContent);
const HOW_MANY_TO_SHOW = DATA.show;

// 2. Hide comics that are not out yet, newest first
const today = new Date().toISOString().slice(0, 10);
const released = DATA.comics
  .filter(c => c.date && c.date <= today)
  .sort((a, b) => b.date.localeCompare(a.date));

// 3. Keep only the newest ones
const latest = released.slice(0, HOW_MANY_TO_SHOW);

document.getElementById("subtitle").textContent =
  latest.length ? "The last " + latest.length + " releases"
                : "No comics yet - run: python3 scrape.py";

// Helper: make an element with a class and text
function make(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text) el.textContent = text;
  return el;
}

// Helper: split "Title #3: Name" into "Title" and "#3"
function splitTitle(title) {
  const match = title.match(/^(.*?)\s*(#\d+)/);
  return match ? { name: match[1], number: match[2] } : { name: title, number: "" };
}

// Title picture, used when a comic has no cover picture
function titleCover(comic) {
  const cover = make("div", "title-cover");
  cover.style.backgroundColor = comic.color || "#ff8fb8";
  const parts = splitTitle(comic.title);
  cover.appendChild(make("span", "cover-publisher", comic.publisher));
  cover.appendChild(make("span", "cover-title", parts.name));
  if (parts.number) cover.appendChild(make("span", "cover-number", parts.number));
  cover.appendChild(make("span", "cover-year", comic.date.slice(0, 4)));
  return cover;
}

// 4. Make one card for each comic
const list = document.getElementById("comic-list");

latest.forEach(function (comic) {
  const card = make("article", "card");

  if (comic.image) {
    const img = document.createElement("img");
    img.src = comic.image;
    img.alt = comic.title;
    // If the picture file is missing, show the title picture instead
    img.onerror = () => img.replaceWith(titleCover(comic));
    card.appendChild(img);
  } else {
    card.appendChild(titleCover(comic));
  }

  card.appendChild(make("h2", "", comic.title));
  card.appendChild(make("p", "info", [comic.date, comic.publisher].filter(Boolean).join(" · ")));
  if (comic.description) card.appendChild(make("p", "", comic.description));

  if (comic.link) {
    const a = make("a", "", "More info →");
    a.href = comic.link;
    a.target = "_blank";
    card.appendChild(a);
  }

  list.appendChild(card);
});