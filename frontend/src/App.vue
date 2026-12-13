<script setup>
import { ref } from "vue";

const question = ref("");
const loading = ref(false);
const error = ref("");
const messages = ref([
  {
    role: "assistant",
    text: "Ask me about the uploaded company documents, for example: How many days of paid leave do employees get?",
    sources: [],
  },
]);

async function send() {
  const q = question.value.trim();
  if (!q || loading.value) return;
  messages.value.push({ role: "user", text: q, sources: [] });
  question.value = "";
  error.value = "";
  loading.value = true;
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q }),
    });
    if (!res.ok) throw new Error(`Backend returned ${res.status}`);
    const data = await res.json();
    messages.value.push({
      role: "assistant",
      text: data.answer,
      sources: data.sources || [],
    });
  } catch (e) {
    error.value =
      "Could not reach the backend. Is FastAPI running on http://127.0.0.1:8000 ? (" +
      e.message +
      ")";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <main class="page">
    <h1>Company AI</h1>
    <p class="hint">Answers only from uploaded company documents, with sources.</p>

    <section class="chat">
      <div v-for="(m, i) in messages" :key="i" :class="['msg', m.role]">
        <div class="bubble">{{ m.text }}</div>
        <ul v-if="m.sources && m.sources.length" class="sources">
          <li v-for="(s, j) in m.sources" :key="j">
            Source: {{ s.source }}<span v-if="s.page != null">, page {{ s.page }}</span>
          </li>
        </ul>
      </div>
      <div v-if="loading" class="msg assistant"><div class="bubble">Thinking…</div></div>
    </section>

    <p v-if="error" class="error">{{ error }}</p>

    <form class="composer" @submit.prevent="send">
      <input
        v-model="question"
        placeholder="Ask a question about company documents…"
        :disabled="loading"
      />
      <button type="submit" :disabled="loading || !question.trim()">Send</button>
    </form>
  </main>
</template>

<style>
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; background: #f4f6f8; color: #17202a; }
.page { max-width: 760px; margin: 0 auto; padding: 32px 16px; }
h1 { margin-bottom: 4px; }
.hint { color: #5d6d7e; margin-top: 0; }
.chat { display: flex; flex-direction: column; gap: 12px; margin: 24px 0; }
.msg.user { align-self: flex-end; text-align: right; }
.bubble { display: inline-block; padding: 10px 14px; border-radius: 14px; background: #fff; border: 1px solid #d5dbdb; white-space: pre-wrap; text-align: left; }
.msg.user .bubble { background: #2e86c1; color: #fff; border-color: #2e86c1; }
.sources { margin: 6px 0 0; padding-left: 18px; color: #5d6d7e; font-size: 13px; text-align: left; }
.error { color: #b03a2e; }
.composer { display: flex; gap: 8px; }
.composer input { flex: 1; padding: 12px; border-radius: 8px; border: 1px solid #aeb6bf; font-size: 16px; }
.composer button { padding: 12px 20px; border: 0; border-radius: 8px; background: #2e86c1; color: #fff; font-size: 16px; cursor: pointer; }
.composer button:disabled { background: #aed6f1; cursor: not-allowed; }
</style>
