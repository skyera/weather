// Runs the render functions of templates/index.html on hostile data and
// prints what each element received as innerHTML.
const fs = require("fs");

const page = fs.readFileSync(process.argv[2], "utf8");
const script = page.slice(
    page.lastIndexOf("<script>") + "<script>".length,
    page.lastIndexOf("</script>")
);

const elements = {};

function createElement() {
    return {
        innerHTML: "",
        style: {},
        classList: { add() {}, remove() {} },
        querySelector: () => createElement(),
    };
}

const document = {
    getElementById: id => (elements[id] ||= createElement()),
    addEventListener() {},
};

// Every field of every item is the same hostile string.
const EVIL = "<img src=x onerror=alert(1)>\"'&";
const item = {
    title: EVIL, link: EVIL, pubDate: EVIL, score: EVIL, comments: EVIL,
    name: EVIL, date: EVIL, year: EVIL, text: EVIL,
};

const calls = {
    renderWisdom: {
        bible_verse: { text: EVIL, reference: EVIL },
        famous_quote: { text: EVIL, author: EVIL },
        random_word: { word: EVIL, definition: EVIL, example: EVIL },
    },
    renderNews: { top_stories: [item], ai_news: [item], hn_stories: [item] },
    renderHolidays: [item],
    renderSystemInfo: {
        uptime: EVIL, cpu_temp: EVIL, memory: EVIL, disk: EVIL,
    },
    renderMovie: { poster: "x", title: EVIL, year: EVIL, description: EVIL },
    renderAlgorithm: {
        name: EVIL, category: EVIL, complexity: EVIL,
        description: EVIL, pseudocode: EVIL,
    },
    renderShortcut: { app: EVIL, shortcut: EVIL, description: EVIL },
    renderThisDayInHistory: {
        date: EVIL, events: [item], births: [item], deaths: [item],
    },
};

const run = new Function("document", "calls", script + `
    const renderers = {
        renderWisdom, renderNews, renderHolidays, renderSystemInfo,
        renderMovie, renderAlgorithm, renderShortcut, renderThisDayInHistory,
    };
    for (const [name, data] of Object.entries(calls)) {
        renderers[name](data);
    }
`);
run(document, calls);

const written = {};
for (const [id, element] of Object.entries(elements)) {
    if (element.innerHTML) {
        written[id] = element.innerHTML;
    }
}
console.log(JSON.stringify(written));
