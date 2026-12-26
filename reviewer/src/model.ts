/** The one server that is asked: whatever speaks the chat interface that most of them have. */

import type { Api, Model } from "@earendil-works/pi-ai";
import { createModels, createProvider } from "@earendil-works/pi-ai/models";
import { openAICompletionsApi } from "@earendil-works/pi-ai/api/openai-completions.lazy";
import type { Job } from "./job.ts";

export const PROVIDER = "own";

export function models(server: Job["server"]) {
  const answer = Math.min(8192, Math.floor(server.room / 4));
  const model: Model<"openai-completions"> = {
    id: server.model,
    name: server.model,
    api: "openai-completions",
    provider: PROVIDER,
    baseUrl: server.url,
    reasoning: server.thinking !== undefined,
    input: ["text"],
    cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0 },
    contextWindow: server.room,
    maxTokens: answer,
    compat: {
      supportsStore: false,
      supportsDeveloperRole: false,
      supportsReasoningEffort: false,
      maxTokensField: "max_tokens",
      sendSessionAffinityHeaders: false,
      // Most servers that are run at home hand this on to the template of the model.
      ...(server.thinking === undefined
        ? {}
        : {
            thinkingFormat: "chat-template" as const,
            chatTemplateKwargs: { enable_thinking: { $var: "thinking.enabled" as const } },
          }),
    },
  };
  const all = createModels();
  all.setProvider(
    createProvider({
      id: PROVIDER,
      name: "The server that was set up",
      baseUrl: server.url,
      auth: { apiKey: { name: "key", resolve: async () => ({ auth: { apiKey: server.key || "none" } }) } },
      models: [model as Model<Api>],
      api: openAICompletionsApi(),
    }),
  );
  return all;
}
