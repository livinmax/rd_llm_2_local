const icons = {
  projects: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M4 6h7l2 2h7v10H4z"/></svg>`,
  folder: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M4 6h6l2 2h8v10H4z"/></svg>`,
  bubble: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M5 4h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H11l-4 4v-4H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg>`,
  trash: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M9 3h6l1 2h4v2H4V5h4zm1 6h2v8h-2zm4 0h2v8h-2zM7 9h2v8H7z"/></svg>`,
  sync: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M12 6V3L7 8l5 5V9a5 5 0 1 1-4.3 2.5L6.2 10A7 7 0 1 0 12 6z"/></svg>`,
  pencil: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M3 17.2V21h3.8L19 8.8 15.2 5z"/></svg>`,
  save: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M5 3h11l3 3v15H5zm2 2v6h8V5zm1 10h8v4H8z"/></svg>`,
  wrench: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M21.7 6.3a5.5 5.5 0 0 1-7.4 7.3L7.2 20.7a2.4 2.4 0 0 1-3.4-3.4l7.1-7.1A5.5 5.5 0 0 1 18.2 2.8l-2.9 2.9 2.5 2.5z"/></svg>`,
  min: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M5 13h14v2H5z"/></svg>`,
  close: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="m6 6 12 12M18 6 6 18" stroke="currentColor" stroke-width="2"/></svg>`,
  copy: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M8 7h10v12H8z"/><path fill="currentColor" d="M6 5h10V3H4v14h2z"/></svg>`,
  clip: `<svg viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="2" d="M8 12.5 14.5 6a3 3 0 0 1 4 4L11 17.5a4 4 0 0 1-6-5.5L12 5"/></svg>`,
  mic: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M12 14a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v5a3 3 0 0 0 3 3zm-5-3h2a5 5 0 0 0 10 0h2a7 7 0 0 1-6 6.9V21h-2v-3.1A7 7 0 0 1 7 11z"/></svg>`,
  plus: `<svg viewBox="0 0 24 24"><path fill="currentColor" d="M11 4h2v16h-2zM4 11h16v2H4z"/></svg>`,
  search: `<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path fill="none" stroke="currentColor" stroke-width="2" d="m15 15 5 5"/></svg>`,
  graph: `<svg viewBox="0 0 24 24"><circle cx="6" cy="7" r="2.2" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="18" cy="7" r="2.2" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="17" r="2.2" fill="none" stroke="currentColor" stroke-width="1.8"/><path fill="none" stroke="currentColor" stroke-width="1.8" d="M8 8.2 10.6 15.2M16 8.2 13.4 15.2M8.2 7h7.6"/></svg>`,
  send: `<svg viewBox="0 0 24 24"><path fill="#eefaf8" d="M3 11 21 3l-8 18-2-7z"/></svg>`,
};

const I18N = {
  ru: {
    appTitle: "jobless",
    projects: "Проекты",
    sideProject: "Проекты",
    sideAgent: "Агенты",
    noProject: "Нет проекта",
    noChat: "Нет чата",
    addProject: "Добавить проект",
    deleteProject: "Удалить проект",
    newChat: "Новый чат",
    sync: "Синхронизация",
    toggleProjects: "Развернуть чаты",
    renameProject: "Переименовать проект",
    renameChat: "Переименовать чат",
    saveChat: "Сохранить чат",
    searchChats: "Поиск по чатам",
    searchPlaceholder: "Слово или фраза",
    searchProject: "Проект",
    searchChat: "Чат",
    searchText: "Текст",
    searchEmpty: "Ничего не найдено",
    searchBusy: "Ищу по чатам…",
    searchFailed: "Поиск не выполнен: {name}",
    settings: "Настройки",
    minimize: "Свернуть чат",
    closeChat: "Закрыть чат",
    attach: "Добавить документ",
    message: "Сообщение",
    mic: "Голосовой ввод",
    send: "Отправить",
    close: "Закрыть",
    copy: "Скопировать сообщение",
    language: "Язык интерфейса",
    languageHint: "Только кнопки и системные названия. Ответ пишется на языке сообщения.",
    tabAgents: "Агенты",
    tabLlm: "LLM",
    tabOcr: "OCR",
    tabVoice: "Голос",
    tabSchema: "Схема",
    temperature: "Температура",
    topP: "Top-p",
    topK: "Top-k",
    context: "Контекстное окно",
    agentName: "Имя",
    agentRole: "Роль",
    agentFile: "Файл",
    agentFileHint: "Путь к md-файлу на этом компьютере. Ссылка, вход, инструкция и формат ответа читаются из текста файла.",
    pickFile: "Выбрать",
    agentsCatalog: "Агенты",
    report: "Отчёт",
    reportGraph: "Граф запроса",
    reportEmpty: "Пока нет запросов. Метрики появятся после следующего ответа.",
    reportFiles: "Файлы-источники",
    reportNoFiles: "Файлы проекта в этот ответ не попали.",
    metricTurns: "Ходы",
    metricPrompt: "Токены запроса",
    metricCompletion: "Токены ответа",
    metricTime: "Время",
    metricErrors: "Ошибки",
    metricTruncated: "Обрезано",
    metricRag: "Вызовы RAG",
    metricRagEmpty: "RAG пустой",
    metricRagHits: "Фрагменты RAG",
    metricAgent: "Вызовы агентов",
    metricAgentErrors: "Ошибки агентов",
    metricRetries: "Повторы вопроса",
    metricFiles: "Файлы в ответах",
    metricChats: "Чаты с ответами",
    metricFilesReady: "Файлы в индексе",
    metricFilesError: "Файлы с ошибкой",
    stepRouter: "Маршрут",
    stepRag: "RAG",
    stepAgent: "Агент",
    stepLlm: "Модель",
    stepSkipped: "не вызывался",
    stepEmpty: "пусто",
    passNative: "ответ",
    passQuestion: "вопрос → en",
    passAnswer: "ответ en",
    passBack: "перевод",
    passMerge: "слияние",
    statusReportFailed: "Отчёт не открылся: {name}",
    newAgent: "Новый агент",
    editAgent: "Изменить агента",
    deleteAgent: "Удалить агента",
    confirmDeleteAgent: "Удалить агента «{name}»? Отметки в проектах снимутся.",
    delete: "Удалить",
    ocrCheck: "Распознавать картинки и сканы",
    ocrHint: "Форматы: jpeg, png, tiff, webp и страницы pdf без текста.",
    voiceCheck: "Кнопка записи в чате",
    voiceReady: "Whisper ONNX найден.",
    voiceMissing: "Для голоса положите ONNX Whisper в models_cache/whisper-base.",
    save: "Сохранить",
    you: "Вы",
    assistant: "Ассистент",
    thinking: "Поиск по проекту и генерация ответа…",
    statusThinking: "Ассистент думает…",
    promptFolder: "Путь к папке документов",
    promptProject: "Имя проекта",
    promptProjectDefault: "Проект",
    promptChat: "Имя чата",
    settingsFor: "проект «{name}»",
    settingsNoProject: "сначала выберите проект",
    confirmTitle: "Подтверждение",
    ok: "ОК",
    cancel: "Отмена",
    confirmDelete: "Удалить проект из jobless? Папка на диске останется.",
    confirmDeleteChat: "Удалить этот чат?",
    deleteChat: "Удалить чат",
    statusProjectAdded: "Проект «{name}» добавлен",
    statusProjectRenamed: "Проект переименован: {name}",
    statusProjectDeleted: "Проект удалён",
    statusChatAdded: "Чат добавлен",
    statusChatDeleted: "Чат «{name}» удалён",
    statusSynced: "Синхронизация завершена",
    statusSyncFailed: "Синхронизация не выполнена: {name}",
    statusSyncing: "Синхронизация…",
    statusIndexing: "Индексация проекта… чат откроется, когда файлы будут в базе",
    statusIndexed: "Индексация завершена. Файлы проекта в базе, можно спрашивать",
    statusIndexFailed: "Индексация не завершилась: {name}",
    statusSettings: "Настройки проекта сохранены",
    statusAgents: "Агенты проекта обновлены",
    statusAgentSaved: "Агент «{name}» сохранён",
    statusAgentDeleted: "Агент «{name}» удалён",
    selectAll: "Все",
    statusChooseAgent: "Сначала выберите агента",
    statusReplyFailed: "Ответ не получен: {name}",
    statusCopied: "Текст скопирован",
    statusCopyFailed: "Не удалось скопировать текст",
    statusHistoryFailed: "История чата не загрузилась: {name}",
    statusAgentNew: "Новый агент",
    statusAgentEdit: "Изменение агента «{name}»",
    statusAgentFields: "Укажите имя, роль и путь к md-файлу",
    seconds: "с",
    flowRequest: "Запрос",
    flowRag: "RAG",
    nodeUser: "Сообщение",
    nodeRoute: "Оркестратор",
    nodeRag: "RAG",
    nodeAnswer: "Ответ",
    nodeChunks: "Чанки",
    nodeEmbed: "e5",
    nodeRerank: "Rerank",
    statusSaved: "Чат сохранён: {name}",
    statusSaveFailed: "Не удалось сохранить: {name}",
    layerSource: "Сорсинг",
    layerDb: "DB",
    layerServices: "Сервисы",
    layerChats: "Чаты",
    layerAgents: "Агенты",
    layerWeb: "Веб",
    layerLlm: "LLM",
    layerLlama: "llama",
    fileCount: "{n} файлов",
    chunkCount: "{n} фрагментов",
    chatOne: "чат",
    chatMany: "чатов",
    messageOne: "сообщение",
    messageMany: "сообщений",
    agentOne: "агент",
    agentMany: "агентов",
    agentNone: "нет агентов",
    webOn: "внешние ссылки",
    webOff: "нет агентов",
    nodeVoice: "Голос",
    nodeSync: "Синхронизация",
    nodeExport: "Экспорт",
    zoomIn: "Увеличить",
    zoomOut: "Уменьшить",
    badJson: "Параметры должны быть JSON",
    bannerExternal: "Модель читается вне папки проекта. Чтобы перенос работал без установки, скопируйте {file} в models_cache.",
    bannerMissing: "Положите официальный {file} в папку models_cache. Файл: <a href=\"{href}\" target=\"_blank\">Qwen2.5-Coder-7B-Instruct-GGUF</a>. Один файл, без частей 00001-of-00002.",
  },
  en: {
    appTitle: "jobless",
    projects: "Projects",
    sideProject: "Projects",
    sideAgent: "Agents",
    noProject: "No project",
    noChat: "No chat",
    addProject: "Add project",
    deleteProject: "Delete project",
    newChat: "New chat",
    sync: "Sync",
    toggleProjects: "Show chats",
    renameProject: "Rename project",
    renameChat: "Rename chat",
    saveChat: "Save chat",
    searchChats: "Search chats",
    searchPlaceholder: "Word or phrase",
    searchProject: "Project",
    searchChat: "Chat",
    searchText: "Text",
    searchEmpty: "Nothing found",
    searchBusy: "Searching chats…",
    searchFailed: "Search failed: {name}",
    settings: "Settings",
    minimize: "Minimize chat",
    closeChat: "Close chat",
    attach: "Add a document",
    message: "Message",
    mic: "Voice input",
    send: "Send",
    close: "Close",
    copy: "Copy message",
    language: "Interface language",
    languageHint: "Buttons and system names only. The reply uses the language of the message.",
    tabAgents: "Agents",
    tabLlm: "LLM",
    tabOcr: "OCR",
    tabVoice: "Voice",
    tabSchema: "Schema",
    temperature: "Temperature",
    topP: "Top-p",
    topK: "Top-k",
    context: "Context window",
    agentName: "Name",
    agentRole: "Role",
    agentFile: "File",
    agentFileHint: "Path to an md file on this computer. The link, input, instruction, and reply format are read from the file.",
    pickFile: "Choose",
    agentsCatalog: "Agents",
    report: "Report",
    reportGraph: "Request graph",
    reportEmpty: "No requests yet. Metrics appear after the next reply.",
    reportFiles: "Source files",
    reportNoFiles: "No project files were used for this reply.",
    metricTurns: "Turns",
    metricPrompt: "Prompt tokens",
    metricCompletion: "Reply tokens",
    metricTime: "Time",
    metricErrors: "Errors",
    metricTruncated: "Cut off",
    metricRag: "RAG calls",
    metricRagEmpty: "Empty RAG",
    metricRagHits: "RAG chunks",
    metricAgent: "Agent calls",
    metricAgentErrors: "Agent errors",
    metricRetries: "Repeated questions",
    metricFiles: "Files in replies",
    metricChats: "Chats with replies",
    metricFilesReady: "Indexed files",
    metricFilesError: "Files with errors",
    stepRouter: "Route",
    stepRag: "RAG",
    stepAgent: "Agent",
    stepLlm: "Model",
    stepSkipped: "not called",
    stepEmpty: "empty",
    passNative: "reply",
    passQuestion: "question → en",
    passAnswer: "reply en",
    passBack: "translate",
    passMerge: "merge",
    statusReportFailed: "Report did not open: {name}",
    newAgent: "New agent",
    editAgent: "Edit agent",
    deleteAgent: "Delete agent",
    confirmDeleteAgent: "Delete agent “{name}”? Project marks will be cleared.",
    delete: "Delete",
    ocrCheck: "Read images and scans",
    ocrHint: "Formats: jpeg, png, tiff, webp, and PDF pages without text.",
    voiceCheck: "Record button in the chat",
    voiceReady: "Whisper ONNX is present.",
    voiceMissing: "For voice, put a Whisper ONNX model in models_cache/whisper-base.",
    save: "Save",
    you: "You",
    assistant: "Assistant",
    thinking: "Searching the project and writing a reply…",
    statusThinking: "The assistant is thinking…",
    promptFolder: "Path to the document folder",
    promptProject: "Project name",
    promptProjectDefault: "Project",
    promptChat: "Chat name",
    settingsFor: "project “{name}”",
    settingsNoProject: "choose a project first",
    confirmTitle: "Confirm",
    ok: "OK",
    cancel: "Cancel",
    confirmDelete: "Remove this project from jobless? The folder on disk stays.",
    confirmDeleteChat: "Delete this chat?",
    deleteChat: "Delete chat",
    statusProjectAdded: "Project “{name}” added",
    statusProjectRenamed: "Project renamed: {name}",
    statusProjectDeleted: "Project removed",
    statusChatAdded: "Chat added",
    statusChatDeleted: "Chat “{name}” deleted",
    statusSynced: "Sync finished",
    statusSyncFailed: "Sync failed: {name}",
    statusSyncing: "Syncing…",
    statusIndexing: "Indexing the project… the chat opens when the files are in the database",
    statusIndexed: "Indexing finished. Project files are in the database, you can ask",
    statusIndexFailed: "Indexing did not finish: {name}",
    statusSettings: "Project settings saved",
    statusAgents: "Project agents updated",
    statusAgentSaved: "Agent “{name}” saved",
    statusAgentDeleted: "Agent “{name}” deleted",
    selectAll: "All",
    statusChooseAgent: "Choose an agent first",
    statusReplyFailed: "No reply: {name}",
    statusCopied: "Text copied",
    statusCopyFailed: "Could not copy the text",
    statusHistoryFailed: "Chat history did not load: {name}",
    statusAgentNew: "New agent",
    statusAgentEdit: "Editing agent “{name}”",
    statusAgentFields: "Enter a name, a role, and a path to an md file",
    seconds: "s",
    flowRequest: "Request",
    flowRag: "RAG",
    nodeUser: "Message",
    nodeRoute: "Orchestrator",
    nodeRag: "RAG",
    nodeAnswer: "Reply",
    nodeChunks: "Chunks",
    nodeEmbed: "e5",
    nodeRerank: "Rerank",
    statusSaved: "Chat saved: {name}",
    statusSaveFailed: "Could not save: {name}",
    layerSource: "Sourcing",
    layerDb: "DB",
    layerServices: "Services",
    layerChats: "Chats",
    layerAgents: "Agents",
    layerWeb: "Web",
    layerLlm: "LLM",
    layerLlama: "llama",
    fileCount: "{n} files",
    chunkCount: "{n} chunks",
    chatOne: "chat",
    chatMany: "chats",
    messageOne: "message",
    messageMany: "messages",
    agentOne: "agent",
    agentMany: "agents",
    agentNone: "no agents",
    webOn: "external links",
    webOff: "no agents",
    nodeVoice: "Voice",
    nodeSync: "Sync",
    nodeExport: "Export",
    zoomIn: "Zoom in",
    zoomOut: "Zoom out",
    badJson: "Parameters must be JSON",
    bannerExternal: "The model is outside the project folder. Copy {file} into models_cache so the folder works on another computer.",
    bannerMissing: "Put the official {file} into models_cache. File: <a href=\"{href}\" target=\"_blank\">Qwen2.5-Coder-7B-Instruct-GGUF</a>. One file, not the 00001-of-00002 parts.",
  },
};

const state = {
  projects: [],
  projectId: null,
  chatId: null,
  agentId: null,
  catalog: [],
  recording: null,
  searchHits: [],
  searchQuery: "",
  searchSeq: 0,
  sending: null,
  shownChatId: null,
  listFocus: "chat",
  scale: 1,
  schema: null,
  report: null,
  reportRun: null,
  reportGraph: false,
  userZoom: false,
  lang: localStorage.getItem("llm-home-lang") === "en" ? "en" : "ru",
  indexReady: false,
  announceIndex: null,
};

function t(key) {
  return (I18N[state.lang] || I18N.ru)[key] || I18N.ru[key] || key;
}

function paintChrome() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-title]").forEach((node) => {
    node.title = t(node.dataset.i18nTitle);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.placeholder = t(node.dataset.i18nPlaceholder);
  });
  const project = currentProject();
  if (!project) document.getElementById("project-name").textContent = t("noProject");
  if (!state.chatId) document.getElementById("chat-name").textContent = t("noChat");
  const language = document.getElementById("language");
  if (language) language.value = state.lang;
}

function setLanguage(lang) {
  const next = lang === "en" ? "en" : "ru";
  const changed = next !== state.lang;
  state.lang = next;
  localStorage.setItem("llm-home-lang", state.lang);
  paintChrome();
  refreshRuntime();
  renderSideAgents();
  if (state.schema) drawGraph();
  if (!document.getElementById("search").hidden && state.searchQuery && state.searchHits) renderSearchHits();
  if (state.report && !document.getElementById("report").hidden) renderReport();
  if (changed && state.chatId && state.projectId) {
    openChat({ id: state.chatId, name: document.getElementById("chat-name").textContent }, { keepFocus: true });
  }
}

function paintIcons() {
  const map = {
    "add-project": icons.folder,
    "delete-project": icons.trash,
    "add-chat": icons.bubble,
    "add-agent": icons.plus,
    "sync-project": icons.sync,
    "save-chat": icons.save,
    "search-chats": icons.search,
    "close-search": icons.close,
    "open-settings": icons.wrench,
    "rename-project": icons.pencil,
    "edit-agent": icons.pencil,
    "delete-agent": icons.trash,
    "rename-chat": icons.pencil,
    "delete-chat": icons.trash,
    "close-agents": icons.close,
    minimize: icons.min,
    "close-chat": icons.close,
    attach: icons.clip,
    mic: icons.mic,
    send: icons.send,
    "save-settings": icons.save,
    "close-settings": icons.close,
    "close-report": icons.close,
    "report-graph": icons.graph,
  };
  for (const [id, svg] of Object.entries(map)) {
    const node = document.getElementById(id);
    if (node) node.innerHTML = svg;
  }
}

async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let detail = response.statusText;
    try { detail = (await response.json()).detail || detail; } catch (_) {}
    throw new Error(detail);
  }
  const type = response.headers.get("content-type") || "";
  if (type.includes("application/json")) return response.json();
  return response;
}

function currentProject() {
  return state.projects.find((item) => item.id === state.projectId);
}

async function loadProjects() {
  state.projects = await api("/api/projects");
  if (!state.projects.length) {
    state.projectId = null;
    state.chatId = null;
    document.getElementById("project-name").textContent = t("noProject");
    document.getElementById("chat-name").textContent = t("noChat");
    document.getElementById("messages").innerHTML = "";
    renderProjects();
    lockComposer(true);
    return;
  }
  if (!state.projectId || !state.projects.some((item) => item.id === state.projectId)) {
    state.projectId = state.projects[0].id;
  }
  renderProjects();
  await openProject(state.projectId, true);
}

function rowButton(icon, title, action) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "icon tiny";
  button.title = title;
  button.innerHTML = icon;
  button.onclick = (event) => {
    event.stopPropagation();
    action();
  };
  return button;
}

function status(key, name) {
  const node = document.getElementById("status");
  if (!node) return;
  node.textContent = t(key).replace("{name}", name || "");
}

function projectIndexed(project) {
  return Boolean(project) && (!project.index_state || project.index_state === "ready");
}

function lockComposer(locked) {
  state.indexReady = !locked;
  for (const id of ["input", "send", "attach", "mic", "add-chat"]) {
    const node = document.getElementById(id);
    if (node) node.disabled = locked;
  }
}

let indexTicket = 0;

function followIndex(projectId) {
  const ticket = ++indexTicket;
  const project = state.projects.find((item) => item.id === projectId);
  const announce = state.announceIndex === projectId;
  if (!project || projectIndexed(project)) {
    lockComposer(!project);
    if (announce && project) {
      state.announceIndex = null;
      status("statusIndexed");
    }
    return;
  }
  lockComposer(true);
  if (project.index_state === "error") {
    status("statusIndexFailed", project.index_error || "");
    return;
  }
  status("statusIndexing");
  const watch = async () => {
    while (ticket === indexTicket && state.projectId === projectId) {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      if (ticket !== indexTicket || state.projectId !== projectId) return;
      let projects;
      try {
        projects = await api("/api/projects");
      } catch (_) {
        continue;
      }
      if (ticket !== indexTicket || state.projectId !== projectId) return;
      state.projects = projects;
      const current = projects.find((item) => item.id === projectId);
      if (!current) return;
      if (current.index_state === "ready") {
        lockComposer(false);
        state.announceIndex = null;
        status("statusIndexed");
        return;
      }
      if (current.index_state === "error") {
        lockComposer(true);
        status("statusIndexFailed", current.index_error || "");
        return;
      }
      status("statusIndexing");
    }
  };
  watch();
}

let askResolve = null;

function closeAsk(value) {
  document.getElementById("ask").hidden = true;
  const resolve = askResolve;
  askResolve = null;
  if (resolve) resolve(value);
}

function ask(kind, text, value) {
  const input = document.getElementById("ask-input");
  const cancel = document.getElementById("ask-cancel");
  document.getElementById("ask-title").textContent = kind === "confirm" ? t("confirmTitle") : "jobless";
  document.getElementById("ask-text").textContent = text;
  input.hidden = kind !== "prompt";
  cancel.hidden = kind === "alert";
  if (kind === "prompt") input.value = value || "";
  document.getElementById("ask").hidden = false;
  (kind === "prompt" ? input : document.getElementById("ask-ok")).focus();
  return new Promise((resolve) => {
    askResolve = resolve;
  });
}

async function askText(text, value) {
  const name = await ask("prompt", text, value);
  return typeof name === "string" ? name.trim() : "";
}

async function renameProject(project) {
  const name = await askText(t("promptProject"), project.name);
  if (!name || !project.id) return;
  await api(`/api/projects/${project.id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  await loadProjects();
  status("statusProjectRenamed", name);
}

async function renameChat(chat) {
  const name = await askText(t("promptChat"), chat.name);
  if (!name || !state.projectId) return;
  await api(`/api/projects/${state.projectId}/chats/${chat.id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (state.chatId === chat.id) document.getElementById("chat-name").textContent = name;
  await openProject(state.projectId, false);
}

async function deleteChat(chat) {
  if (!state.projectId || !(await ask("confirm", t("confirmDeleteChat")))) return;
  await api(`/api/projects/${state.projectId}/chats/${chat.id}`, { method: "DELETE" });
  if (state.chatId === chat.id) state.chatId = null;
  status("statusChatDeleted", chat.name);
  await openProject(state.projectId, true);
}

function renderProjects() {
  const root = document.getElementById("project-list");
  root.innerHTML = "";
  for (const project of state.projects) {
    const block = document.createElement("div");
    const row = document.createElement("div");
    row.className = "list-row";
    const button = document.createElement("button");
    button.className = "project";
    button.dataset.projectId = project.id;
    button.textContent = `${project.name} · ${project.chats}`;
    button.onclick = () => {
      state.listFocus = "project";
      openProject(project.id, true);
    };
    row.append(button);
    block.appendChild(row);
    const chats = document.createElement("div");
    chats.dataset.chats = project.id;
    block.appendChild(chats);
    root.appendChild(block);
  }
}

async function openProject(projectId, reloadChats) {
  state.projectId = projectId;
  const project = currentProject();
  document.getElementById("project-name").textContent = project ? project.name : t("noProject");
  renderProjects();
  const chats = await api(`/api/projects/${projectId}/chats`);
  const box = document.querySelector(`[data-chats="${projectId}"]`);
  if (box) {
    box.innerHTML = "";
    for (const chat of chats) {
      const row = document.createElement("div");
      row.className = "list-row";
      const button = document.createElement("button");
      button.className = "chat-item";
      button.dataset.chatId = chat.id;
      button.textContent = chat.name;
      button.onclick = () => openChat(chat);
      row.append(button);
      box.appendChild(row);
    }
  }
  if (chats.length) {
    const selected = chats.find((chat) => chat.id === state.chatId) || chats[0];
    if (reloadChats || selected.id !== state.chatId) {
      await openChat(selected, { keepFocus: state.listFocus === "project" });
    }
  } else {
    state.chatId = null;
    document.getElementById("chat-name").textContent = t("noChat");
    document.getElementById("messages").innerHTML = "";
  }
  paintSelection();
  await adoptProjectLanguage(projectId);
  paintScope();
  followIndex(projectId);
  if (!document.getElementById("settings").hidden) await openSettings();
}

function paintSelection() {
  const projectOn = state.listFocus === "project";
  document.querySelectorAll("#project-list .project").forEach((node) => {
    node.classList.toggle("active", projectOn && node.dataset.projectId === state.projectId);
  });
  document.querySelectorAll("#project-list .chat-item").forEach((node) => {
    node.classList.toggle("active", !projectOn && node.dataset.chatId === state.chatId);
  });
}

async function openChat(chat, options = {}) {
  const same = state.shownChatId === chat.id;
  if (!options.keepFocus) state.listFocus = "chat";
  state.chatId = chat.id;
  document.getElementById("chat-name").textContent = chat.name;
  paintSelection();
  if (state.sending === chat.id && same) {
    if (options.messageId) focusMessage(options.messageId);
    return;
  }
  const log = document.getElementById("messages");
  let messages;
  try {
    messages = await api(`/api/projects/${state.projectId}/chats/${chat.id}/messages`);
  } catch (error) {
    status("statusHistoryFailed", error.message);
    return;
  }
  if (!messages.length && same && log.childElementCount) return;
  log.innerHTML = "";
  state.shownChatId = chat.id;
  let target = null;
  for (const message of messages) {
    const node = appendMessage(message.role, message.content, message.id, message);
    if (options.messageId && message.id === options.messageId) target = node;
  }
  if (target) focusMessage(options.messageId);
  else log.scrollTop = log.scrollHeight;
}

function focusMessage(messageId) {
  const node = document.querySelector(`#messages [data-message-id="${CSS.escape(messageId)}"]`);
  document.querySelectorAll("#messages .bubble.found").forEach((item) => item.classList.remove("found"));
  if (!node) return;
  node.classList.add("found");
  node.scrollIntoView({ block: "end" });
}

function markedSnippet(text, query) {
  const frag = document.createDocumentFragment();
  const needle = query.trim().toLocaleLowerCase();
  const folded = text.toLocaleLowerCase();
  if (!needle) {
    frag.append(document.createTextNode(text));
    return frag;
  }
  let cursor = 0;
  while (cursor < text.length) {
    const at = folded.indexOf(needle, cursor);
    if (at < 0) {
      frag.append(document.createTextNode(text.slice(cursor)));
      break;
    }
    if (at > cursor) frag.append(document.createTextNode(text.slice(cursor, at)));
    const mark = document.createElement("mark");
    mark.textContent = text.slice(at, at + needle.length);
    frag.append(mark);
    cursor = at + needle.length;
  }
  return frag;
}

function setSearchHead(visible) {
  document.querySelector(".search-head").hidden = !visible;
}

function renderSearchHits() {
  const list = document.getElementById("search-results");
  list.replaceChildren();
  if (!state.searchQuery || !state.searchHits) {
    setSearchHead(false);
    return;
  }
  if (!state.searchHits.length) {
    setSearchHead(false);
    const note = document.createElement("p");
    note.className = "search-note";
    note.textContent = t("searchEmpty");
    list.appendChild(note);
    return;
  }
  setSearchHead(true);
  for (const hit of state.searchHits) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "search-hit";
    if (hit.message_id === state.foundMessageId) button.classList.add("active");
    const project = document.createElement("span");
    project.textContent = hit.project_name;
    const chat = document.createElement("span");
    chat.textContent = hit.chat_name;
    const snippet = document.createElement("span");
    snippet.append(markedSnippet(hit.snippet, state.searchQuery));
    button.append(project, chat, snippet);
    button.onclick = () => openSearchHit(hit);
    list.appendChild(button);
  }
}

async function openSearchHit(hit) {
  state.foundMessageId = hit.message_id;
  renderSearchHits();
  state.listFocus = "chat";
  if (state.projectId !== hit.project_id) {
    state.chatId = hit.chat_id;
    await openProject(hit.project_id, true);
  }
  await openChat({ id: hit.chat_id, name: hit.chat_name }, { messageId: hit.message_id });
}

function scheduleSearch() {
  window.clearTimeout(state.searchTimer);
  state.searchTimer = window.setTimeout(runSearch, 400);
}

async function runSearch() {
  const query = document.getElementById("search-input").value.trim();
  const seq = ++state.searchSeq;
  state.searchQuery = query;
  state.foundMessageId = null;
  const list = document.getElementById("search-results");
  if (!query) {
    state.searchHits = [];
    setSearchHead(false);
    list.replaceChildren();
    return;
  }
  state.searchHits = null;
  setSearchHead(false);
  list.replaceChildren();
  const note = document.createElement("p");
  note.className = "search-note";
  note.textContent = t("searchBusy");
  list.appendChild(note);
  try {
    const hits = await api("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    if (seq !== state.searchSeq) return;
    state.searchHits = hits;
    renderSearchHits();
  } catch (error) {
    if (seq !== state.searchSeq) return;
    state.searchHits = [];
    setSearchHead(false);
    list.replaceChildren();
    const failed = document.createElement("p");
    failed.className = "search-note";
    failed.textContent = t("searchFailed").replace("{name}", error.message);
    list.appendChild(failed);
  }
}

function openSearch() {
  window.clearTimeout(state.searchTimer);
  state.searchSeq += 1;
  state.searchQuery = "";
  state.searchHits = [];
  state.foundMessageId = null;
  const input = document.getElementById("search-input");
  input.value = "";
  document.getElementById("search-results").replaceChildren();
  setSearchHead(false);
  document.getElementById("search").hidden = false;
  input.focus();
}

function closeSearch() {
  window.clearTimeout(state.searchTimer);
  state.searchSeq += 1;
  document.getElementById("search").hidden = true;
}

function copyText(text) {
  const host = window.pywebview && window.pywebview.api && window.pywebview.api.copy_text;
  if (host) {
    host(text).then(
      (ok) => status(ok ? "statusCopied" : "statusCopyFailed"),
      () => status("statusCopyFailed"),
    );
    return;
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  area.focus();
  area.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch (_) {
    ok = false;
  }
  area.remove();
  if (ok) {
    status("statusCopied");
    return;
  }
  const clip = navigator.clipboard;
  if (!clip) {
    status("statusCopyFailed");
    return;
  }
  clip.writeText(text).then(
    () => status("statusCopied"),
    () => status("statusCopyFailed"),
  );
}

function openExternal(url) {
  const host = window.pywebview && window.pywebview.api && window.pywebview.api.open_url;
  if (host) {
    host(url);
    return;
  }
  window.open(url, "_blank", "noopener");
}

function linkify(text) {
  const frag = document.createDocumentFragment();
  const pattern = /\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|https?:\/\/[^\s<>"']+/gi;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    const start = match.index;
    if (start > last) frag.append(document.createTextNode(text.slice(last, start)));
    let href = match[2] || match[0];
    let label = match[1] || match[0];
    let tail = "";
    if (!match[1]) {
      while (/[),.;:!?]$/.test(href)) {
        tail = href.slice(-1) + tail;
        href = href.slice(0, -1);
        label = href;
      }
    }
    const link = document.createElement("a");
    link.href = href;
    link.textContent = label;
    link.title = href;
    link.onclick = (event) => {
      event.preventDefault();
      openExternal(href);
    };
    frag.append(link);
    if (tail) frag.append(document.createTextNode(tail));
    last = start + match[0].length;
  }
  if (last < text.length) frag.append(document.createTextNode(text.slice(last)));
  return frag;
}

function setMessageText(bubble, content) {
  const text = content || "";
  bubble.dataset.text = text;
  const body = bubble.querySelector(".body");
  body.replaceChildren(linkify(text));
}

function appendMessage(role, content, id, meta) {
  const bubble = document.createElement("article");
  bubble.className = "bubble " + (role === "user" ? "user" : "assistant");
  if (id) bubble.dataset.messageId = id;
  const head = document.createElement("header");
  head.innerHTML = `<span>${role === "user" ? t("you") : t("assistant")}</span>`;
  const copy = document.createElement("button");
  copy.type = "button";
  copy.className = "icon tiny";
  copy.title = t("copy");
  copy.innerHTML = icons.copy;
  copy.onclick = () => copyText(bubble.dataset.text || "");
  head.appendChild(copy);
  const body = document.createElement("div");
  body.className = "body";
  bubble.append(head, body);
  setMessageText(bubble, content);
  if (role === "assistant") paintMeta(bubble, meta);
  document.getElementById("messages").appendChild(bubble);
  return bubble;
}

function paintMeta(bubble, meta) {
  if (!meta || meta.completion_tokens == null || meta.completion_tokens === "") return;
  let node = bubble.querySelector(".meta");
  if (!node) {
    node = document.createElement("div");
    node.className = "meta";
    bubble.appendChild(node);
  }
  const seconds = Number(meta.elapsed_ms || 0) / 1000;
  const time = seconds > 0 ? (seconds < 10 ? seconds.toFixed(1) : String(Math.round(seconds))) : "—";
  node.textContent = `${meta.completion_tokens} / ${time} ${t("seconds")}`;
}

async function refreshRuntime() {
  const status = await api("/api/runtime");
  const banner = document.getElementById("banner");
  const voice = document.getElementById("voice-status");
  if (voice) {
    voice.textContent = status.whisper_ready ? t("voiceReady") : t("voiceMissing");
  }
  if (status.ready && status.bundled) {
    banner.hidden = true;
    return;
  }
  banner.hidden = false;
  const href = status.repo;
  const fileName = status.file || "qwen2.5-coder-7b-instruct-q4_k_m.gguf";
  const key = status.ready ? "bannerExternal" : "bannerMissing";
  banner.innerHTML = t(key).replaceAll("{file}", fileName).replaceAll("{href}", href);
}

function showEntered(node) {
  if (node && node.isConnected) node.scrollIntoView({ block: "start" });
}

async function readEvents(response, onEvent) {
  if (!response.body) {
    const raw = await response.text();
    for (const line of raw.split("\n")) {
      if (line.trim()) onEvent(JSON.parse(line));
    }
    return;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let split = buffer.indexOf("\n");
      while (split >= 0) {
        const line = buffer.slice(0, split).trim();
        buffer = buffer.slice(split + 1);
        if (line) onEvent(JSON.parse(line));
        split = buffer.indexOf("\n");
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) onEvent(JSON.parse(buffer.trim()));
  } finally {
    try { await reader.cancel(); } catch (_) {}
  }
}

async function sendMessage(text) {
  const chatId = state.chatId;
  const projectId = state.projectId;
  state.sending = chatId;
  state.shownChatId = chatId;
  const entered = appendMessage("user", text);
  const wait = appendMessage("assistant", t("thinking"));
  const bubble = document.getElementById("messages").lastElementChild;
  const line = document.getElementById("status");
  status("statusThinking");
  showEntered(entered);
  let failed = false;
  let finished = false;
  let frame = 0;
  let pending = "";
  const paint = (content) => {
    if (!bubble.isConnected || state.chatId !== chatId) return;
    const log = document.getElementById("messages");
    const stick = log.scrollHeight - log.scrollTop - log.clientHeight < 120;
    setMessageText(bubble, content);
    if (stick) log.scrollTop = log.scrollHeight;
  };
  try {
    const response = await fetch(`/api/projects/${projectId}/chats/${chatId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) {
      let detail = response.statusText;
      try { detail = (await response.json()).detail || detail; } catch (_) {}
      throw new Error(detail);
    }
    await readEvents(response, (event) => {
      if (event.event === "text") {
        pending = event.text || "";
        if (line) line.textContent = "";
        if (frame) return;
        frame = requestAnimationFrame(() => {
          frame = 0;
          paint(pending);
        });
        return;
      }
      if (event.event === "done") {
        finished = true;
        pending = event.content || "";
        if (frame) cancelAnimationFrame(frame);
        frame = 0;
        if (bubble.isConnected && state.chatId === chatId) {
          if (event.message_id) bubble.dataset.messageId = event.message_id;
          paint(event.content || "");
          paintMeta(bubble, event);
        }
        return;
      }
      if (event.event === "error") throw new Error(event.detail || t("statusReplyFailed"));
    });
    if (!finished) throw new Error(t("statusReplyFailed").replace("{name}", ""));
  } catch (error) {
    failed = true;
    if (frame) cancelAnimationFrame(frame);
    if (bubble.isConnected && state.chatId === chatId) {
      setMessageText(bubble, error.message);
    }
    status("statusReplyFailed", error.message);
  } finally {
    if (state.sending === chatId) state.sending = null;
    if (!failed && line) line.textContent = "";
  }
  if (state.chatId === chatId && !bubble.isConnected) {
    await openChat({ id: chatId, name: document.getElementById("chat-name").textContent }, { keepFocus: true });
  }
  showEntered(entered);
  return wait;
}

async function host(method) {
  if (window.pywebview && window.pywebview.api) {
    await window.pywebview.api[method]();
    return true;
  }
  return false;
}

function esc(value) {
  return String(value).replace(/[&<>]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[ch]));
}

function qty(count, one, many) {
  return `${count} ${Number(count) === 1 ? one : many}`;
}

function fill(key, values) {
  return Object.entries(values).reduce(
    (text, [name, value]) => text.replace(`{${name}}`, value),
    t(key),
  );
}

function syncSlider(input) {
  const out = document.getElementById(`${input.name}-out`);
  if (!out) return;
  const number = Number(input.value);
  out.textContent = input.name === "top_k" ? String(Math.round(number)) : number.toFixed(2);
}

function settingsBody(form) {
  return {
    temperature: Number(form.temperature.value),
    top_p: Number(form.top_p.value),
    top_k: Number(form.top_k.value),
    context: Number(form.context.value),
    ocr_enabled: [...document.querySelectorAll("#ocr-list input[data-format]:checked")].some(
      (node) => node.dataset.format !== "html",
    ),
    ocr_formats: [...document.querySelectorAll("#ocr-list input[data-format]:checked")]
      .map((node) => node.dataset.format)
      .join(","),
    voice_enabled: form.voice_enabled.checked,
    language: form.language.value === "en" ? "en" : "ru",
  };
}

const GRAPH = { width: 980, height: 440 };

function fitGraph() {
  const host = document.getElementById("graph");
  if (!host || host.clientHeight < 40) return;
  const fit = Math.min(host.clientWidth / GRAPH.width, host.clientHeight / GRAPH.height);
  state.scale = Math.max(0.45, Math.min(1.6, Math.round(fit * 10) / 10));
}

function zoomBy(delta) {
  state.userZoom = true;
  state.scale = Math.min(2.2, Math.max(0.45, Math.round((state.scale + delta) * 10) / 10));
  const label = document.getElementById("zoom-label");
  if (label) label.textContent = `${Math.round(state.scale * 100)}%`;
  if (state.schema) drawGraph();
}

function drawGraph() {
  const data = state.schema;
  const hostNode = document.getElementById("graph");
  if (!data || !hostNode) return;
  const names = data.agent_names || [];
  const agentDetail = names.length ? names.slice(0, 3).join(", ") : t("agentNone");
  const nodes = [
    { id: "user", x: 90, y: 90, w: 130, label: t("nodeUser"), detail: "" },
    { id: "route", x: 270, y: 90, w: 150, label: t("nodeRoute"), detail: "rag · agent" },
    { id: "rag", x: 480, y: 90, w: 130, label: t("nodeRag"), detail: fill("chunkCount", { n: data.chunks }) },
    { id: "llm", x: 700, y: 90, w: 160, label: "Qwen2.5", detail: "7B" },
    { id: "answer", x: 890, y: 90, w: 120, label: t("nodeAnswer"), detail: "" },
    { id: "agents", x: 270, y: 190, w: 180, label: t("layerAgents"), detail: agentDetail },
    { id: "folder", x: 90, y: 340, w: 140, label: t("layerSource"), detail: fill("fileCount", { n: data.files }) },
    { id: "chunks", x: 280, y: 340, w: 120, label: t("nodeChunks"), detail: "" },
    { id: "embed", x: 450, y: 340, w: 110, label: t("nodeEmbed"), detail: "768" },
    { id: "faiss", x: 620, y: 340, w: 120, label: "FAISS", detail: "" },
    { id: "rerank", x: 800, y: 340, w: 130, label: t("nodeRerank"), detail: "top 5" },
  ];
  const byId = Object.fromEntries(nodes.map((node) => [node.id, node]));
  const edges = [
    ["user", "route"],
    ["route", "rag"],
    ["rag", "llm"],
    ["llm", "answer"],
    ["route", "agents"],
    ["agents", "llm"],
    ["folder", "chunks"],
    ["chunks", "embed"],
    ["embed", "faiss"],
    ["faiss", "rerank"],
    ["rerank", "rag"],
  ];
  const width = GRAPH.width;
  const height = GRAPH.height;
  const lines = edges.map(([from, to]) => {
    const a = byId[from];
    const b = byId[to];
    if (Math.abs(a.y - b.y) < 8) {
      const left = a.x < b.x ? a : b;
      const right = a.x < b.x ? b : a;
      return `<path d="M ${left.x + left.w / 2} ${left.y} L ${right.x - right.w / 2} ${right.y}" fill="none" stroke="#0f7c84" stroke-width="1.8" marker-end="url(#arrow)" />`;
    }
    const down = a.y < b.y;
    const y1 = down ? a.y + 22 : a.y - 22;
    const y2 = down ? b.y - 22 : b.y + 22;
    return `<path d="M ${a.x} ${y1} C ${a.x} ${(y1 + y2) / 2}, ${b.x} ${(y1 + y2) / 2}, ${b.x} ${y2}" fill="none" stroke="#0f7c84" stroke-width="1.8" marker-end="url(#arrow)" />`;
  }).join("");
  const boxes = nodes.map((node) => `
    <g transform="translate(${node.x} ${node.y})">
      <title>${esc(node.detail || node.label)}</title>
      <rect x="${-node.w / 2}" y="-22" width="${node.w}" height="44" rx="10" fill="#f4fbfa" stroke="#0f7c84" />
      <text text-anchor="middle" y="${node.detail ? -2 : 5}" font-size="13" fill="#14343a">${esc(node.label)}</text>
      ${node.detail ? `<text text-anchor="middle" y="14" font-size="11" fill="#1a7a72">${esc(node.detail).slice(0, 28)}</text>` : ""}
    </g>`).join("");
  const pixelW = Math.round(width * state.scale);
  const pixelH = Math.round(height * state.scale);
  hostNode.innerHTML = `
    <svg width="${pixelW}" height="${pixelH}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, sans-serif">
      <defs>
        <marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
          <path d="M0,0 L7,3 L0,6" fill="#0f7c84" />
        </marker>
      </defs>
      <rect x="16" y="48" width="948" height="176" rx="14" fill="#d4f3ee" />
      <rect x="16" y="252" width="948" height="168" rx="14" fill="#d4f3ee" />
      <text x="28" y="36" font-size="15" font-weight="700" fill="#14656c">${esc(t("flowRequest"))}</text>
      <text x="28" y="274" font-size="15" font-weight="700" fill="#14656c">${esc(t("flowRag"))}</text>
      ${lines}${boxes}
    </svg>`;
  const label = document.getElementById("zoom-label");
  if (label) label.textContent = `${Math.round(state.scale * 100)}%`;
}

async function adoptProjectLanguage(projectId) {
  const settings = await api(`/api/projects/${projectId}/settings`);
  const lang = settings.language === "en" ? "en" : "ru";
  if (lang === state.lang) return;
  setLanguage(lang);
}

const CHAT_METRICS = [
  ["turns", "metricTurns"],
  ["prompt_tokens", "metricPrompt"],
  ["completion_tokens", "metricCompletion"],
  ["elapsed_ms", "metricTime"],
  ["errors", "metricErrors"],
  ["truncated", "metricTruncated"],
  ["rag_calls", "metricRag"],
  ["rag_empty", "metricRagEmpty"],
  ["rag_hits", "metricRagHits"],
  ["agent_calls", "metricAgent"],
  ["agent_errors", "metricAgentErrors"],
  ["retries", "metricRetries"],
  ["files_used", "metricFiles"],
];

const PROJECT_METRICS = [
  ["chats", "metricChats"],
  ["files_ready", "metricFilesReady"],
  ["files_error", "metricFilesError"],
  ...CHAT_METRICS,
];

const PASS_LABEL = {
  native: "passNative",
  question_en: "passQuestion",
  answer_en: "passAnswer",
  answer_back: "passBack",
  merge: "passMerge",
};

function metricText(key, value) {
  if (key === "elapsed_ms") return `${(Number(value || 0) / 1000).toFixed(1)} ${t("seconds")}`;
  return String(value ?? 0);
}

function passText(code) {
  return t(PASS_LABEL[code] || code);
}

function fileName(path) {
  const parts = String(path || "").split(/[\\/]/);
  return parts[parts.length - 1] || path;
}

function currentRun() {
  const runs = state.report && state.report.runs ? state.report.runs : [];
  if (!runs.length) return null;
  const index = state.reportRun == null ? runs.length - 1 : state.reportRun;
  return runs[index] || runs[runs.length - 1];
}

async function openReport() {
  if (!state.projectId) return;
  const projectScope = state.listFocus === "project" || !state.chatId;
  const path = projectScope
    ? `/api/projects/${state.projectId}/metrics`
    : `/api/projects/${state.projectId}/chats/${state.chatId}/metrics`;
  state.report = await api(path);
  state.reportRun = state.report.runs.length ? state.report.runs.length - 1 : null;
  state.reportGraph = false;
  renderReport();
  document.getElementById("report").hidden = false;
}

function renderReport() {
  const data = state.report;
  const title = document.getElementById("report-title");
  const stats = document.getElementById("report-stats");
  const flow = document.getElementById("report-flow");
  const graphButton = document.getElementById("report-graph");
  if (!data || !title || !stats) return;
  title.textContent = data.title || t("report");
  graphButton.classList.toggle("on", state.reportGraph);
  const fields = data.scope === "project" ? PROJECT_METRICS : CHAT_METRICS;
  stats.innerHTML = "";
  for (const [key, label] of fields) {
    const card = document.createElement("div");
    card.className = "report-stat";
    const name = document.createElement("span");
    name.textContent = t(label);
    const value = document.createElement("strong");
    value.textContent = metricText(key, data.metrics[key]);
    card.append(name, value);
    stats.appendChild(card);
  }
  flow.hidden = !state.reportGraph;
  if (!state.reportGraph) return;
  renderRuns();
  drawRunGraph(currentRun());
  renderRunFiles(currentRun());
}

function renderRuns() {
  const host = document.getElementById("report-runs");
  const runs = state.report.runs || [];
  host.innerHTML = "";
  if (!runs.length) {
    const empty = document.createElement("p");
    empty.className = "hint";
    empty.textContent = t("reportEmpty");
    host.appendChild(empty);
    return;
  }
  runs.forEach((run, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "report-run" + (run === currentRun() ? " active" : "");
    const meta = document.createElement("b");
    const when = (run.at || "").replace("T", " ").slice(0, 16);
    const scope = run.chat_name ? `${run.chat_name} · ` : "";
    meta.textContent = `${scope}${when} · ${run.work || run.route || ""}`;
    const question = document.createElement("span");
    question.textContent = run.question || "";
    button.append(meta, question);
    button.onclick = () => {
      state.reportRun = index;
      renderReport();
    };
    host.appendChild(button);
  });
}

function renderRunFiles(run) {
  const list = document.getElementById("report-files");
  list.innerHTML = "";
  const title = document.createElement("li");
  title.textContent = t("reportFiles");
  list.appendChild(title);
  const files = run && run.files ? run.files : [];
  if (!files.length) {
    const empty = document.createElement("li");
    empty.textContent = t("reportNoFiles");
    list.appendChild(empty);
    return;
  }
  for (const file of files) {
    const item = document.createElement("li");
    item.textContent = `${file.path} · ${file.chunks}`;
    list.appendChild(item);
  }
}

function stepDetail(step) {
  if (!step || step.skipped) return t("stepSkipped");
  if (step.id === "llm") {
    const codes = step.passes || [];
    return codes.length ? codes.map(passText).join(", ") : step.detail || "";
  }
  if (step.id === "rag") {
    if (step.empty) return t("stepEmpty");
    return fill("chunkCount", { n: step.hits || 0 });
  }
  if (step.id === "agent") return step.detail || (step.ok ? "" : t("metricErrors"));
  if (step.id === "error") return step.detail || t("metricErrors");
  return step.detail || "";
}

function drawRunGraph(run) {
  const host = document.getElementById("report-graph-view");
  if (!host) return;
  if (!run) {
    host.innerHTML = "";
    return;
  }
  const byId = Object.fromEntries((run.steps || []).map((step) => [step.id, step]));
  const chain = byId.error
    ? [
        { id: "question", label: t("nodeUser") },
        { id: "error", label: t("metricErrors") },
        { id: "answer", label: t("nodeAnswer") },
      ]
    : [
        { id: "question", label: t("nodeUser") },
        { id: "router", label: t("stepRouter") },
        { id: "rag", label: t("stepRag") },
        { id: "agent", label: t("stepAgent") },
        { id: "llm", label: t("stepLlm") },
        { id: "answer", label: t("nodeAnswer") },
      ];
  const nodes = chain.map((item, index) => {
    const step = byId[item.id];
    const skipped = item.id !== "question" && item.id !== "answer" && (!step || step.skipped);
    const ok = item.id === "answer" ? run.ok : item.id === "question" || skipped || !step || step.ok;
    return {
      ...item,
      x: 110 + index * 175,
      y: 78,
      w: 148,
      detail: item.id === "question" ? (run.work || run.route || "") : item.id === "answer" ? (run.ok ? "" : t("metricErrors")) : stepDetail(step),
      skipped,
      ok,
    };
  });
  const files = (run.files || []).slice(0, 6);
  files.forEach((file, index) => {
    nodes.push({
      id: `file-${index}`,
      label: fileName(file.path),
      detail: fill("chunkCount", { n: file.chunks }),
      x: 110 + index * 175,
      y: 230,
      w: 160,
      skipped: false,
      ok: true,
      file: true,
    });
  });
  const byNode = Object.fromEntries(nodes.map((node) => [node.id, node]));
  const edges = byId.error
    ? [["question", "error"], ["error", "answer"]]
    : [
        ["question", "router"],
        ["router", "rag"],
        ["router", "agent"],
        ["rag", "llm"],
        ["agent", "llm"],
        ["llm", "answer"],
      ];
  for (let index = 0; index < files.length; index += 1) edges.push(["rag", `file-${index}`]);
  const width = 1160;
  const height = files.length ? 300 : 160;
  const lines = edges.map(([from, to]) => {
    const a = byNode[from];
    const b = byNode[to];
    if (!a || !b) return "";
    const muted = a.skipped || b.skipped;
    const color = muted ? "#9bb8b6" : "#0f7c84";
    if (Math.abs(a.y - b.y) < 8) {
      const left = a.x < b.x ? a : b;
      const right = a.x < b.x ? b : a;
      return `<path d="M ${left.x + left.w / 2} ${left.y} L ${right.x - right.w / 2} ${right.y}" fill="none" stroke="${color}" stroke-width="1.8" marker-end="url(#report-arrow)" />`;
    }
    const y1 = a.y + 22;
    const y2 = b.y - 22;
    return `<path d="M ${a.x} ${y1} C ${a.x} ${(y1 + y2) / 2}, ${b.x} ${(y1 + y2) / 2}, ${b.x} ${y2}" fill="none" stroke="${color}" stroke-width="1.8" marker-end="url(#report-arrow)" />`;
  }).join("");
  const boxes = nodes.map((node) => {
    const stroke = node.skipped ? "#9bb8b6" : node.ok ? "#0f7c84" : "#b42318";
    const fillColor = node.skipped ? "#f7fbfb" : node.file ? "#fff8ee" : "#f4fbfa";
    return `
      <g transform="translate(${node.x} ${node.y})">
        <title>${esc(node.detail || node.label)}</title>
        <rect x="${-node.w / 2}" y="-22" width="${node.w}" height="44" rx="10" fill="${fillColor}" stroke="${stroke}" />
        <text text-anchor="middle" y="${node.detail ? -2 : 5}" font-size="13" fill="#14343a">${esc(node.label).slice(0, 22)}</text>
        ${node.detail ? `<text text-anchor="middle" y="14" font-size="11" fill="#1a7a72">${esc(node.detail).slice(0, 24)}</text>` : ""}
      </g>`;
  }).join("");
  host.innerHTML = `
    <svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" font-family="Segoe UI, sans-serif">
      <defs>
        <marker id="report-arrow" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
          <path d="M0,0 L7,3 L0,6" fill="#0f7c84" />
        </marker>
      </defs>
      ${lines}${boxes}
    </svg>`;
}

function paintScope() {
  const node = document.getElementById("settings-scope");
  if (!node) return;
  const project = currentProject();
  node.textContent = project
    ? t("settingsFor").replace("{name}", project.name)
    : t("settingsNoProject");
}

let agentEditId = null;

function showAgentForm(agent) {
  const form = document.getElementById("agent-form");
  document.getElementById("agent-form-title").textContent = t(agent ? "editAgent" : "newAgent");
  form.name.value = agent ? agent.name : "";
  form.role.value = agent ? agent.role : "";
  form.file_path.value = agent ? agent.file_path : "";
  agentEditId = agent ? agent.id : null;
  document.getElementById("agents").hidden = false;
  form.name.focus();
}

function hideAgentForm() {
  document.getElementById("agents").hidden = true;
  agentEditId = null;
}

function agentLine(agent) {
  return agent.name;
}

function legacyCopy(agent) {
  return /(?:^|[\\/])legacy-/i.test(agent.file_path || "");
}

function uniqueAgents(agents) {
  const byKey = new Map();
  for (const agent of agents) {
    const key = `${(agent.name || "").trim()}\n${(agent.role || "").trim()}`.toLocaleLowerCase();
    const prev = byKey.get(key);
    if (!prev) {
      byKey.set(key, { ...agent });
      continue;
    }
    const chosen = legacyCopy(prev) && !legacyCopy(agent) ? { ...agent } : prev;
    chosen.enabled = Boolean(prev.enabled || agent.enabled);
    byKey.set(key, chosen);
  }
  return [...byKey.values()];
}

function groupAgents(agents) {
  const groups = new Map();
  for (const agent of uniqueAgents(agents)) {
    const role = agent.role || "";
    if (!groups.has(role)) groups.set(role, []);
    groups.get(role).push(agent);
  }
  return [...groups.keys()].sort((a, b) => a.localeCompare(b)).map((role) => ({
    role,
    agents: groups.get(role).sort((a, b) => a.name.localeCompare(b.name)),
  }));
}

function paintMaster(master, boxes) {
  const picked = boxes.filter((node) => node.checked).length;
  master.checked = boxes.length > 0 && picked === boxes.length;
  master.indeterminate = picked > 0 && picked < boxes.length;
}

async function renderSideAgents() {
  const agents = await api("/api/agents");
  state.catalog = agents;
  if (!agents.some((agent) => agent.id === state.agentId)) state.agentId = null;
  const list = document.getElementById("agent-side-list");
  list.innerHTML = "";
  if (!agents.length) {
    const empty = document.createElement("p");
    empty.className = "side-empty";
    empty.textContent = t("agentNone");
    list.appendChild(empty);
    return;
  }
  for (const group of groupAgents(agents)) {
    const title = document.createElement("div");
    title.className = "side-group";
    title.textContent = group.role;
    list.appendChild(title);
    for (const agent of group.agents) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "project" + (agent.id === state.agentId ? " active" : "");
      button.dataset.id = agent.id;
      button.textContent = agentLine(agent);
      button.title = agent.file_path;
      button.onclick = () => {
        state.agentId = agent.id;
        list.querySelectorAll(".project").forEach((node) => {
          node.classList.toggle("active", node.dataset.id === agent.id);
        });
      };
      list.appendChild(button);
    }
  }
}

function selectedAgent() {
  return state.catalog.find((agent) => agent.id === state.agentId) || null;
}

async function removeAgent(agent) {
  const message = t("confirmDeleteAgent").replace("{name}", agent.name);
  if (!(await ask("confirm", message))) return;
  await api(`/api/agents/${agent.id}`, { method: "DELETE" });
  if (agentEditId === agent.id) hideAgentForm();
  if (state.agentId === agent.id) state.agentId = null;
  status("statusAgentDeleted", agent.name);
  await renderSideAgents();
  if (!document.getElementById("settings").hidden) await renderProjectAgents();
}

function selectSettingsTab(name) {
  document.querySelectorAll(".tabs button").forEach((item) => {
    item.classList.toggle("active", item.dataset.tab === name);
  });
  document.querySelectorAll("[data-panel]").forEach((panel) => {
    panel.hidden = panel.dataset.panel !== name;
  });
  if (name === "schema" && state.schema) {
    if (!state.userZoom) fitGraph();
    drawGraph();
  }
}

async function openProjectAgents() {
  if (!state.projectId) return;
  await openSettings();
  selectSettingsTab("agents");
}

async function renderProjectAgents() {
  const list = document.getElementById("agent-list");
  list.innerHTML = "";
  if (!state.projectId) {
    list.textContent = t("settingsNoProject");
    return;
  }
  const agents = await api(`/api/projects/${state.projectId}/agents`);
  if (!agents.length) {
    list.textContent = t("agentNone");
    return;
  }
  const master = document.createElement("input");
  master.type = "checkbox";
  const masterLabel = document.createElement("label");
  masterLabel.className = "check check-all";
  const masterText = document.createElement("span");
  masterText.textContent = t("selectAll");
  masterLabel.append(masterText, master);
  list.appendChild(masterLabel);
  const boxes = [];
  for (const group of groupAgents(agents)) {
    const title = document.createElement("div");
    title.className = "group-label";
    title.textContent = group.role;
    list.appendChild(title);
    for (const agent of group.agents) {
      const label = document.createElement("label");
      label.className = "check";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = agent.enabled;
      input.dataset.id = agent.id;
      input.onchange = () => {
        paintMaster(master, boxes);
        saveProjectAgents();
      };
      const span = document.createElement("span");
      span.textContent = agentLine(agent);
      span.title = agent.file_path;
      label.append(span, input);
      list.appendChild(label);
      boxes.push(input);
    }
  }
  paintMaster(master, boxes);
  master.onchange = () => {
    const next = master.checked;
    for (const box of boxes) box.checked = next;
    master.indeterminate = false;
    saveProjectAgents();
  };
}

const OCR_FORMATS = ["jpeg", "png", "tiff", "webp", "pdf"];

function renderOcrFormats(selected) {
  const list = document.getElementById("ocr-list");
  if (!list) return;
  const enabled = new Set(
    (selected || "jpeg,png,tiff,webp,pdf").split(",").map((item) => item.trim()).filter(Boolean),
  );
  list.innerHTML = "";
  const master = document.createElement("input");
  master.type = "checkbox";
  const masterLabel = document.createElement("label");
  masterLabel.className = "check check-all";
  const masterText = document.createElement("span");
  masterText.textContent = t("selectAll");
  masterLabel.append(masterText, master);
  list.appendChild(masterLabel);
  const boxes = [];
  for (const format of OCR_FORMATS) {
    const label = document.createElement("label");
    label.className = "check";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.dataset.format = format;
    input.checked = enabled.has(format);
    input.onchange = () => paintMaster(master, boxes);
    const span = document.createElement("span");
    span.textContent = format;
    label.append(span, input);
    list.appendChild(label);
    boxes.push(input);
  }
  paintMaster(master, boxes);
  master.onchange = () => {
    const next = master.checked;
    for (const box of boxes) box.checked = next;
    master.indeterminate = false;
  };
}

async function saveProjectAgents() {
  const ids = [...document.querySelectorAll("#agent-list input[data-id]:checked")].map((node) => node.dataset.id);
  await api(`/api/projects/${state.projectId}/agents`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });
  state.schema = await api(`/api/projects/${state.projectId}/schema`);
  if (document.querySelector('.tabs button[data-tab="schema"]').classList.contains("active")) drawGraph();
  status("statusAgents");
}

async function openSettings() {
  if (!state.projectId) return;
  const form = document.getElementById("settings-form");
  form.language.value = state.lang;
  paintScope();
  document.getElementById("settings").hidden = false;
  await renderProjectAgents();
  const settings = await api(`/api/projects/${state.projectId}/settings`);
  form.temperature.value = settings.temperature;
  form.top_p.value = settings.top_p;
  form.top_k.value = settings.top_k;
  ["temperature", "top_p", "top_k"].forEach((name) => syncSlider(form[name]));
  form.context.value = settings.context;
  renderOcrFormats(settings.ocr_formats);
  form.voice_enabled.checked = settings.voice_enabled;
  form.language.value = settings.language === "en" ? "en" : "ru";
  state.schema = await api(`/api/projects/${state.projectId}/schema`);
  state.userZoom = false;
  drawGraph();
  document.getElementById("settings").hidden = false;
}

document.addEventListener("DOMContentLoaded", async () => {
  paintIcons();
  paintChrome();
  document.getElementById("settings").hidden = true;
  document.getElementById("agents").hidden = true;
  await refreshRuntime();
  await loadProjects();
  await renderSideAgents();

  document.getElementById("ask-form").onsubmit = (event) => {
    event.preventDefault();
    const input = document.getElementById("ask-input");
    closeAsk(input.hidden ? true : input.value);
  };
  document.getElementById("ask-cancel").onclick = () => {
    closeAsk(document.getElementById("ask-input").hidden ? false : null);
  };
  document.getElementById("ask").addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    closeAsk(document.getElementById("ask-input").hidden ? false : null);
  });
  document.getElementById("add-project").onclick = async () => {
    const picked = await api("/api/pick-folder", { method: "POST" });
    const folder = picked.path;
    if (!folder) return;
    const name = await askText(t("promptProject"), t("promptProjectDefault"));
    if (!name) return;
    const created = await api("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, folder }),
    });
    state.projectId = created.id;
    state.chatId = created.chat_id;
    state.announceIndex = created.id;
    await loadProjects();
  };
  document.getElementById("add-chat").onclick = async () => {
    if (!state.projectId) return;
    const created = await api(`/api/projects/${state.projectId}/chats`, { method: "POST" });
    state.chatId = created.id;
    state.listFocus = "chat";
    await openProject(state.projectId, true);
    status("statusChatAdded");
  };
  document.getElementById("delete-project").onclick = async () => {
    if (!state.projectId || !(await ask("confirm", t("confirmDelete")))) return;
    await api(`/api/projects/${state.projectId}`, { method: "DELETE" });
    state.projectId = null;
    state.chatId = null;
    document.getElementById("settings").hidden = true;
    await loadProjects();
    status("statusProjectDeleted");
  };
  document.getElementById("sync-project").onclick = async () => {
    if (!state.projectId) return;
    const projectId = state.projectId;
    const indexing = !projectIndexed(currentProject());
    if (indexing) {
      lockComposer(true);
      status("statusIndexing");
    } else {
      status("statusSyncing");
    }
    try {
      await api(`/api/projects/${projectId}/sync`, { method: "POST" });
      state.projects = await api("/api/projects");
      const project = state.projects.find((item) => item.id === projectId);
      if (state.projectId !== projectId) return;
      if (projectIndexed(project)) {
        lockComposer(false);
        status(indexing ? "statusIndexed" : "statusSynced");
      } else {
        followIndex(projectId);
      }
    } catch (error) {
      status(indexing ? "statusIndexFailed" : "statusSyncFailed", error.message);
    }
  };
  document.getElementById("save-chat").onclick = () => {
    const menu = document.getElementById("save-menu");
    menu.hidden = !menu.hidden;
  };
  document.getElementById("save-menu").onclick = async (event) => {
    const fmt = event.target.dataset.fmt;
    if (!fmt || !state.chatId) return;
    document.getElementById("save-menu").hidden = true;
    const chatName = document.getElementById("chat-name").textContent || "chat";
    const safe = chatName.replace(/[^\w\u0400-\u04FF \-]+/g, "").trim() || "chat";
    const ext = fmt === "docx" ? "docx" : fmt;
    let path = "";
    if (window.pywebview && window.pywebview.api && window.pywebview.api.save_dialog) {
      path = await window.pywebview.api.save_dialog(`${safe}.${ext}`, fmt);
      if (!path) return;
    }
    try {
      const result = await api(`/api/projects/${state.projectId}/chats/${state.chatId}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fmt, path }),
      });
      status("statusSaved", result.path);
    } catch (error) {
      status("statusSaveFailed", error.message);
    }
  };
  document.getElementById("rename-project").onclick = () => {
    if (!state.projectId) return;
    const project = currentProject();
    if (project) renameProject(project);
  };
  document.getElementById("open-settings").onclick = () => {
    if (!state.projectId) return;
    openSettings();
  };
  document.getElementById("close-settings").onclick = () => {
    document.getElementById("settings").hidden = true;
  };
  document.getElementById("open-report").onclick = () => {
    openReport().catch((error) => status("statusReportFailed", error.message));
  };
  document.getElementById("close-report").onclick = () => {
    document.getElementById("report").hidden = true;
  };
  document.getElementById("report-graph").onclick = () => {
    state.reportGraph = !state.reportGraph;
    renderReport();
  };
  document.getElementById("rename-chat").onclick = () => {
    if (!state.projectId || !state.chatId) return;
    renameChat({ id: state.chatId, name: document.getElementById("chat-name").textContent });
  };
  document.getElementById("delete-chat").onclick = () => {
    if (!state.projectId || !state.chatId) return;
    deleteChat({ id: state.chatId, name: document.getElementById("chat-name").textContent });
  };
  document.getElementById("add-agent").onclick = () => {
    status("statusAgentNew");
    showAgentForm(null);
  };
  document.getElementById("edit-agent").onclick = () => {
    const agent = selectedAgent();
    if (!agent) {
      status("statusChooseAgent");
      return;
    }
    status("statusAgentEdit", agent.name);
    showAgentForm(agent);
  };
  document.getElementById("delete-agent").onclick = () => {
    const agent = selectedAgent();
    if (!agent) {
      status("statusChooseAgent");
      return;
    }
    removeAgent(agent);
  };
  document.getElementById("close-agents").onclick = hideAgentForm;
  document.getElementById("agent-form-cancel").onclick = hideAgentForm;
  document.getElementById("pick-agent-file").onclick = async () => {
    const picked = await api("/api/pick-file", { method: "POST" });
    if (picked.path) document.getElementById("agent-form").file_path.value = picked.path;
  };
  document.getElementById("agent-form").onsubmit = async (event) => {
    event.preventDefault();
    const form = event.target;
    const body = {
      name: form.name.value.trim(),
      role: form.role.value.trim(),
      file_path: form.file_path.value.trim(),
    };
    if (!body.name || !body.role || !body.file_path) {
      status("statusAgentFields");
      return;
    }
    try {
      if (agentEditId) {
        await api(`/api/agents/${agentEditId}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
      } else {
        await api("/api/agents", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
      }
      hideAgentForm();
      status("statusAgentSaved", body.name);
      await renderSideAgents();
      if (!document.getElementById("settings").hidden) await renderProjectAgents();
    } catch (error) {
      status("statusSaveFailed", error.message);
      await ask("alert", error.message);
    }
  };
  document.getElementById("language").onchange = async () => {
    const form = document.getElementById("settings-form");
    setLanguage(form.language.value);
    if (!state.projectId || !form.top_p.value) return;
    await api(`/api/projects/${state.projectId}/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settingsBody(form)),
    });
    status("statusSettings");
  };
  document.querySelectorAll(".slider input").forEach((input) => {
    input.addEventListener("input", () => syncSlider(input));
    syncSlider(input);
  });
  document.getElementById("zoom-in").onclick = () => zoomBy(0.1);
  document.getElementById("zoom-out").onclick = () => zoomBy(-0.1);
  document.getElementById("graph").addEventListener("wheel", (event) => {
    event.preventDefault();
    zoomBy(event.deltaY < 0 ? 0.1 : -0.1);
  }, { passive: false });
  document.querySelectorAll(".tabs button").forEach((button) => {
    button.onclick = () => selectSettingsTab(button.dataset.tab);
  });
  document.getElementById("settings-form").onsubmit = async (event) => {
    event.preventDefault();
    const form = event.target;
    if (!state.projectId) {
      setLanguage(form.language.value);
      document.getElementById("settings").hidden = true;
      return;
    }
    await api(`/api/projects/${state.projectId}/settings`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settingsBody(form)),
    });
    setLanguage(form.language.value);
    document.getElementById("settings").hidden = true;
    status("statusSettings");
  };
  document.getElementById("minimize").onclick = async () => {
    if (!(await host("minimize"))) document.body.classList.toggle("collapsed");
  };
  document.getElementById("close-chat").onclick = () => host("hide_window");
  document.getElementById("search-chats").onclick = () => openSearch();
  document.getElementById("close-search").onclick = () => closeSearch();
  document.getElementById("search").addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    event.preventDefault();
    closeSearch();
  });
  document.getElementById("search-input").addEventListener("input", () => scheduleSearch());
  document.getElementById("search-form").onsubmit = (event) => {
    event.preventDefault();
    window.clearTimeout(state.searchTimer);
    runSearch();
  };
  document.getElementById("attach").onclick = () => document.getElementById("file").click();
  document.getElementById("file").onchange = async (event) => {
    const file = event.target.files[0];
    if (!file || !state.chatId) return;
    const body = new FormData();
    body.append("file", file);
    await api(`/api/projects/${state.projectId}/chats/${state.chatId}/files`, { method: "POST", body });
  };
  document.getElementById("mic").onclick = async () => {
    if (state.recording) {
      state.recording.stop();
      return;
    }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (error) {
      await ask("alert", error.message);
      return;
    }
    const recorder = new MediaRecorder(stream);
    const parts = [];
    recorder.ondataavailable = (event) => parts.push(event.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((track) => track.stop());
      state.recording = null;
      const body = new FormData();
      body.append("file", new Blob(parts, { type: "audio/webm" }), "voice.webm");
      try {
        const result = await api(`/api/projects/${state.projectId}/voice`, { method: "POST", body });
        document.getElementById("input").value = result.text;
      } catch (error) {
        await ask("alert", error.message);
      }
    };
    state.recording = recorder;
    recorder.start();
  };
  const composer = document.getElementById("composer");
  document.getElementById("input").addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    composer.requestSubmit();
  });
  composer.onsubmit = async (event) => {
    event.preventDefault();
    const input = document.getElementById("input");
    const text = input.value.trim();
    if (!text || !state.chatId || state.sending || !state.indexReady) return;
    input.value = "";
    await sendMessage(text);
  };
});
