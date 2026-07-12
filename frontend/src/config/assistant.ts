import assistantConfig from "../../../ai_configs/assistant.json";

interface AssistantConfig {
  name: string;
  role: string;
  company: {
    name: string;
    description: string;
    headquarters: string;
    locations: string[];
    contactEmail: string;
  };
  greeting: string;
}

const config = assistantConfig as AssistantConfig;

export const ASSISTANT_NAME = config.name;
export const COMPANY_NAME = config.company.name;
export const ASSISTANT_GREETING = config.greeting
  .replace("{name}", config.name)
  .replace("{company.name}", config.company.name);
