"use client";

import { useState, useRef, useEffect } from "react";
import {
  Send,
  Building2,
  Phone,
  Globe,
  ExternalLink,
  AlertCircle,
  CheckCircle2,
  Loader2,
  Star,
} from "lucide-react";
import ReactMarkdown from "react-markdown";

interface Citation {
  source_id: string;
  url: string;
  title: string;
  quote?: string;
}

interface SuggestedAction {
  action_type: string;
  description: string;
  target: string;
  requires_approval: boolean;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  suggested_actions?: SuggestedAction[];
  confidence?: "high" | "medium" | "low";
  caveats?: string[];
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: input,
          conversation_id: conversationId,
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to get response");
      }

      const data = await response.json();

      if (!conversationId) {
        setConversationId(data.conversation_id);
      }

      const assistantMessage: Message = {
        id: data.message_id,
        role: "assistant",
        content: data.answer,
        citations: data.citations,
        suggested_actions: data.suggested_actions,
        confidence: data.confidence,
        caveats: data.caveats,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error("Error:", error);
      const errorMessage: Message = {
        id: Date.now().toString(),
        role: "assistant",
        content:
          "I'm sorry, I encountered an error while processing your request. Please try again.",
        confidence: "low",
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(e);
    }
  };

  const exampleQuestions = [
    "How do I get a business license in DC?",
    "Who handles property tax questions?",
    "What do I need to register my car?",
    "How do I open a restaurant in DC?",
  ];

  return (
    <div className="flex h-screen">
      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full">
        {/* Header */}
        <header className="bg-dc-blue text-white px-6 py-4 shadow-lg">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-dc-red flex items-center justify-center">
              <Star className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">DC 411</h1>
              <p className="text-white/70 text-sm">
                Your DC Government Concierge
              </p>
            </div>
          </div>
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center px-4">
              <div className="w-20 h-20 rounded-full bg-dc-blue/10 flex items-center justify-center mb-6">
                <Building2 className="w-10 h-10 text-dc-blue" />
              </div>
              <h2 className="text-2xl font-bold text-dc-gray-800 mb-2">
                Welcome to DC 411
              </h2>
              <p className="text-dc-gray-500 max-w-md mb-8">
                Ask me anything about Washington, DC government services,
                agencies, permits, licenses, and more.
              </p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full max-w-lg">
                {exampleQuestions.map((question, i) => (
                  <button
                    key={i}
                    onClick={() => setInput(question)}
                    className="text-left p-3 rounded-lg bg-white border border-dc-gray-200 
                             hover:border-dc-blue hover:shadow-md transition-all text-sm
                             text-dc-gray-700 hover:text-dc-blue"
                  >
                    {question}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((message) => (
              <div
                key={message.id}
                className={`message-enter ${
                  message.role === "user" ? "flex justify-end" : ""
                }`}
              >
                <div
                  className={`max-w-[85%] ${
                    message.role === "user"
                      ? "bg-dc-blue text-white rounded-2xl rounded-br-md px-4 py-3"
                      : "bg-white rounded-2xl rounded-bl-md px-5 py-4 shadow-sm border border-dc-gray-100"
                  }`}
                >
                  {message.role === "assistant" ? (
                    <div className="space-y-4">
                      {/* Confidence indicator */}
                      {message.confidence && (
                        <div className="flex items-center gap-2 text-xs">
                          {message.confidence === "high" ? (
                            <span className="flex items-center gap-1 text-green-600">
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              High confidence
                            </span>
                          ) : message.confidence === "medium" ? (
                            <span className="flex items-center gap-1 text-dc-gold">
                              <AlertCircle className="w-3.5 h-3.5" />
                              Medium confidence
                            </span>
                          ) : (
                            <span className="flex items-center gap-1 text-dc-red">
                              <AlertCircle className="w-3.5 h-3.5" />
                              Low confidence
                            </span>
                          )}
                        </div>
                      )}

                      {/* Answer */}
                      <div className="prose prose-sm max-w-none text-dc-gray-700">
                        <ReactMarkdown>{message.content}</ReactMarkdown>
                      </div>

                      {/* Caveats */}
                      {message.caveats && message.caveats.length > 0 && (
                        <div className="text-xs text-dc-gray-500 bg-dc-gray-50 rounded-lg p-3 border-l-2 border-dc-gold">
                          {message.caveats.map((caveat, i) => (
                            <p key={i}>{caveat}</p>
                          ))}
                        </div>
                      )}

                      {/* Citations */}
                      {message.citations && message.citations.length > 0 && (
                        <div className="border-t border-dc-gray-100 pt-3 mt-3">
                          <p className="text-xs font-medium text-dc-gray-500 mb-2">
                            Sources
                          </p>
                          <div className="flex flex-wrap gap-2">
                            {message.citations.map((citation, i) => (
                              <a
                                key={i}
                                href={citation.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1.5 text-xs bg-dc-gray-50 
                                         hover:bg-dc-blue/5 text-dc-blue px-2.5 py-1.5 rounded-full
                                         transition-colors"
                              >
                                <Globe className="w-3 h-3" />
                                {citation.title}
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Suggested Actions */}
                      {message.suggested_actions &&
                        message.suggested_actions.length > 0 && (
                          <div className="border-t border-dc-gray-100 pt-3 mt-3">
                            <p className="text-xs font-medium text-dc-gray-500 mb-2">
                              Next Steps
                            </p>
                            <div className="space-y-2">
                              {message.suggested_actions.map((action, i) => (
                                <a
                                  key={i}
                                  href={
                                    action.action_type === "visit_url"
                                      ? action.target
                                      : action.action_type === "call"
                                      ? `tel:${action.target}`
                                      : "#"
                                  }
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="flex items-center gap-2 text-sm text-dc-blue 
                                           hover:bg-dc-blue/5 p-2 rounded-lg transition-colors"
                                >
                                  {action.action_type === "visit_url" ? (
                                    <Globe className="w-4 h-4" />
                                  ) : action.action_type === "call" ? (
                                    <Phone className="w-4 h-4" />
                                  ) : (
                                    <ExternalLink className="w-4 h-4" />
                                  )}
                                  {action.description}
                                </a>
                              ))}
                            </div>
                          </div>
                        )}
                    </div>
                  ) : (
                    <p>{message.content}</p>
                  )}
                </div>
              </div>
            ))
          )}

          {/* Loading indicator */}
          {isLoading && (
            <div className="message-enter">
              <div className="bg-white rounded-2xl rounded-bl-md px-5 py-4 shadow-sm border border-dc-gray-100 inline-block">
                <div className="flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-dc-blue" />
                  <span className="text-sm text-dc-gray-500">
                    Looking that up...
                  </span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="border-t border-dc-gray-200 bg-white px-4 py-4">
          <form onSubmit={sendMessage} className="flex gap-3">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about DC government services..."
              rows={1}
              className="flex-1 resize-none rounded-xl border border-dc-gray-200 px-4 py-3
                       focus:outline-none focus:ring-2 focus:ring-dc-blue/20 focus:border-dc-blue
                       placeholder:text-dc-gray-400 text-dc-gray-700"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="bg-dc-blue text-white rounded-xl px-4 py-3 
                       hover:bg-dc-blue/90 disabled:opacity-50 disabled:cursor-not-allowed
                       transition-colors flex items-center justify-center"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
          <p className="text-xs text-dc-gray-400 text-center mt-3">
            DC 411 provides general guidance. Always verify with official DC
            government sources.
          </p>
        </div>
      </div>
    </div>
  );
}

