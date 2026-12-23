// Real answers from llama3.2:3b, shown where the page is hosted without the Python app.
export const EXAMPLE_INVOICE = {
  filename: "01-office-supplies-us.pdf (sample with invented data)",
  invoice: {
    vendor: {
      name: "Maple & Finch Office Supply LLC",
      address: "480 Example Avenue, Suite 12\nPortland, OR 97200, USA",
      tax_id: "00-1234567",
    },
    customer: {
      name: "Harborview Dental Group",
      address: "15 Sample Street\nSeattle, WA 98100, USA",
      tax_id: "00-7654321",
    },
    invoice_number: "INV-2026-0417",
    date: "March 14, 2026",
    currency: null,
    subtotal: 1248.5,
    tax: 99.88,
    total_amount: 1348.38,
  },
  unverified: [],
};

export const EXAMPLE_POSTS = {
  source_title: "How to Do Great Work, by Paul Graham",
  model: "llama3.2:3b",
  attempts: 1,
  posts: [
    {
      text: "Curiosity, delight, and the desire to do something impressive are the three most powerful motives for doing great work.",
      length: 119,
      source_quote:
        "The three most powerful motives are curiosity, delight, and the desire to do something impressive.",
    },
    {
      text: "Educational systems often pretend it's easy to choose a field, but they expect you to commit to it long before you know what it's really like.",
      length: 142,
      source_quote:
        "The educational systems in most countries pretend it's easy. They expect you to commit to a field long before you could know what it's really like.",
    },
  ],
};

// For http://paulgraham.com/greatwork.html
export const EXAMPLE_DESCRIPTION = {
  main_idea:
    "Great work is often the result of a combination of curiosity, interest, and ambition, and requires taking action and being open to new experiences and opportunities.",
  description:
    "A person is shown standing in front of a large, old-fashioned keyhole with a magnifying glass in hand. The keyhole is surrounded by a halo of light, and the background is a warm, gradient blue, suggesting a sense of discovery and exploration. The art style is whimsical and dreamlike, with bold lines and textures.",
};
