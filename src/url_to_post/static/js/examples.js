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

// For samples/outlines/workflows-vs-agents.txt
export const EXAMPLE_WORKFLOW = [
  {
    "type": "started",
    "step": 1,
    "pattern": "sequential",
    "title": "Write draft 1",
    "at": 0.0
  },
  {
    "type": "finished",
    "step": 1,
    "at": 11.6,
    "text": "# Understanding AI Workflows and Agents\n\nWhen it comes to Artificial Intelligence (AI), two concepts are often used interchangeably: AI workflows and AI agents. However, they serve different purposes and have distinct characteristics.\n\nAn AI workflow is a series of pre-defined steps that are executed in a specific order. These steps are typically coded into the workflow, making it a predictable and repeatable process. Workflows are often used in tasks such as data processing, image recognition, and natural language processing.\n\nOn the other hand, an AI agent is a self-contained entity that can choose its own next step and select the tools to use. Unlike workflows, agents are not predetermined and can adapt to new situations. This flexibility makes agents more suitable for complex tasks that require human-like intelligence.\n\nOne key advantage of workflows is that they are easier to test and run than agents. Since the steps are fixed in code, you can reproduce the same results every time. However, this also means that workflows can be inflexible and may not be able to handle unexpected situations.\n\nDespite these advantages, it's still essential to verify the results of AI workflows and agents, as models can make mistakes. While workflows may be more reliable, agents can provide more innovative and creative solutions. By understanding the differences between workflows and agents, you can choose the best approach for your specific AI project."
  },
  {
    "type": "started",
    "step": 2,
    "pattern": "repeat",
    "title": "Evaluate draft 1",
    "at": 11.6
  },
  {
    "type": "finished",
    "step": 2,
    "at": 15.5,
    "text": "These points are missing or unclear:\n- Workflows are easier to test and cheaper to run"
  },
  {
    "type": "started",
    "step": 3,
    "pattern": "conditional",
    "title": "Is the draft good enough?",
    "at": 15.5
  },
  {
    "type": "finished",
    "step": 3,
    "at": 15.5,
    "text": "No. Write a better draft."
  },
  {
    "type": "started",
    "step": 4,
    "pattern": "repeat",
    "title": "Write draft 2",
    "at": 15.5
  },
  {
    "type": "finished",
    "step": 4,
    "at": 30.1,
    "text": "# Understanding AI Workflows and Agents\n\nWhen it comes to Artificial Intelligence (AI), two concepts are often used interchangeably: AI workflows and AI agents. However, they serve different purposes and have distinct characteristics.\n\nAn AI workflow is a series of pre-defined steps that are executed in a specific order. These steps are typically coded into the workflow, making it a predictable and repeatable process. Workflows are often used in tasks such as data processing, image recognition, and natural language processing.\n\nOn the other hand, an AI agent is a self-contained entity that can choose its own next step and select the tools to use. Unlike workflows, agents are not predetermined and can adapt to new situations. This flexibility makes agents more suitable for complex tasks that require human-like intelligence.\n\nOne key advantage of workflows is that they are easier to test and run than agents. Since the steps are fixed in code, you can reproduce the same results every time, without incurring the costs associated with training and fine-tuning an agent. Additionally, workflows are typically cheaper to run, as they don't require the same level of computational resources as agents. However, this also means that workflows can be inflexible and may not be able to handle unexpected situations.\n\nDespite these advantages, it's still essential to verify the results of AI workflows and agents, as models can make mistakes. While workflows may be more reliable, agents can provide more innovative and creative solutions. By understanding the differences between workflows and agents, you can choose the best approach for your specific AI project."
  },
  {
    "type": "started",
    "step": 5,
    "pattern": "repeat",
    "title": "Evaluate draft 2",
    "at": 30.1
  },
  {
    "type": "finished",
    "step": 5,
    "at": 33.7,
    "text": "Outline points covered: 5."
  },
  {
    "type": "started",
    "step": 6,
    "pattern": "conditional",
    "title": "Is the draft good enough?",
    "at": 33.7
  },
  {
    "type": "finished",
    "step": 6,
    "at": 33.7,
    "text": "Yes. Leave the loop."
  },
  {
    "type": "started",
    "step": 7,
    "pattern": "parallel",
    "title": "Write LinkedIn post",
    "at": 33.7
  },
  {
    "type": "started",
    "step": 8,
    "pattern": "parallel",
    "title": "Describe picture",
    "at": 33.7
  },
  {
    "type": "finished",
    "step": 7,
    "at": 39.1,
    "text": "Understanding the difference between AI workflows and agents is crucial for choosing the right approach for your project. Workflows are predictable and repeatable, making them ideal for tasks like data processing, but can be inflexible and prone to errors. Agents, on the other hand, offer flexibility and adaptability, but require more computational resources and training. By understanding their strengths and weaknesses, you can select the best approach for your AI project and reap its benefits. #AI #MachineLearning"
  },
  {
    "type": "finished",
    "step": 8,
    "at": 45.4,
    "text": "A simple drawing of a robot with a toolbox in one hand and a clipboard with steps written on it in the other hand. The robot is standing in front of a computer screen with a workflow diagram on it. The toolbox has a mix of coding symbols and images of data, images, and natural language processing elements around it. The background is a simple, clean white or light gray color, with a subtle grid pattern to represent the predictability of workflows."
  },
  {
    "type": "result",
    "at": 45.4,
    "article": "# Understanding AI Workflows and Agents\n\nWhen it comes to Artificial Intelligence (AI), two concepts are often used interchangeably: AI workflows and AI agents. However, they serve different purposes and have distinct characteristics.\n\nAn AI workflow is a series of pre-defined steps that are executed in a specific order. These steps are typically coded into the workflow, making it a predictable and repeatable process. Workflows are often used in tasks such as data processing, image recognition, and natural language processing.\n\nOn the other hand, an AI agent is a self-contained entity that can choose its own next step and select the tools to use. Unlike workflows, agents are not predetermined and can adapt to new situations. This flexibility makes agents more suitable for complex tasks that require human-like intelligence.\n\nOne key advantage of workflows is that they are easier to test and run than agents. Since the steps are fixed in code, you can reproduce the same results every time, without incurring the costs associated with training and fine-tuning an agent. Additionally, workflows are typically cheaper to run, as they don't require the same level of computational resources as agents. However, this also means that workflows can be inflexible and may not be able to handle unexpected situations.\n\nDespite these advantages, it's still essential to verify the results of AI workflows and agents, as models can make mistakes. While workflows may be more reliable, agents can provide more innovative and creative solutions. By understanding the differences between workflows and agents, you can choose the best approach for your specific AI project.",
    "linkedin_post": "Understanding the difference between AI workflows and agents is crucial for choosing the right approach for your project. Workflows are predictable and repeatable, making them ideal for tasks like data processing, but can be inflexible and prone to errors. Agents, on the other hand, offer flexibility and adaptability, but require more computational resources and training. By understanding their strengths and weaknesses, you can select the best approach for your AI project and reap its benefits. #AI #MachineLearning",
    "picture": "A simple drawing of a robot with a toolbox in one hand and a clipboard with steps written on it in the other hand. The robot is standing in front of a computer screen with a workflow diagram on it. The toolbox has a mix of coding symbols and images of data, images, and natural language processing elements around it. The background is a simple, clean white or light gray color, with a subtle grid pattern to represent the predictability of workflows."
  }
];
