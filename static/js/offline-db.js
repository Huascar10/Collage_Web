/* IndexedDB local para modo offline read-write de Nuestra Historia */
(function () {
  const DB_NAME = "NuestraHistoriaDB";
  const DB_VERSION = 1;

  function openDB() {
    return new Promise((resolve, reject) => {
      if (!("indexedDB" in window)) {
        reject(new Error("IndexedDB no está disponible en este navegador."));
        return;
      }
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (event) => {
        const db = event.target.result;
        if (!db.objectStoreNames.contains("memories")) {
          db.createObjectStore("memories", { keyPath: "id" });
        }
        if (!db.objectStoreNames.contains("sync_queue")) {
          const store = db.createObjectStore("sync_queue", { keyPath: "client_operation_id" });
          store.createIndex("status", "status", { unique: false });
          store.createIndex("created_at", "created_at", { unique: false });
        }
        if (!db.objectStoreNames.contains("meta")) {
          db.createObjectStore("meta", { keyPath: "key" });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function withStore(storeName, mode, operation) {
    const db = await openDB();
    return new Promise((resolve, reject) => {
      const tx = db.transaction(storeName, mode);
      const store = tx.objectStore(storeName);
      let result;
      try {
        result = operation(store);
      } catch (err) {
        reject(err);
        return;
      }
      tx.oncomplete = () => resolve(result && "result" in result ? result.result : result);
      tx.onerror = () => reject(tx.error);
    });
  }

  window.NHOfflineDB = {
    async saveCachedMemories(memories) {
      const db = await openDB();
      return new Promise((resolve, reject) => {
        const tx = db.transaction(["memories", "meta"], "readwrite");
        const memStore = tx.objectStore("memories");
        memStore.clear();
        for (const item of memories) {
          memStore.put(item);
        }
        tx.objectStore("meta").put({
          key: "last_sync_at",
          value: new Date().toISOString()
        });
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => reject(tx.error);
      });
    },

    async getCachedMemories() {
      const items = await withStore("memories", "readonly", (s) => s.getAll());
      return (items || []).sort((a, b) => (b.event_date || "").localeCompare(a.event_date || ""));
    },

    async getMeta(key) {
      const row = await withStore("meta", "readonly", (s) => s.get(key));
      return row ? row.value : null;
    },

    async setMeta(key, value) {
      return withStore("meta", "readwrite", (s) => s.put({ key, value }));
    },

    async enqueueOperation(entry) {
      const record = {
        client_operation_id: entry.client_operation_id,
        type: entry.type || "create_memory",
        payload: entry.payload || {},
        photos: entry.photos || [],
        status: "pending",
        retries: 0,
        last_error: "",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      };
      await withStore("sync_queue", "readwrite", (s) => s.put(record));
      return record;
    },

    async updateQueueItem(record) {
      record.updated_at = new Date().toISOString();
      await withStore("sync_queue", "readwrite", (s) => s.put(record));
      return record;
    },

    async removeQueueItem(clientOperationId) {
      await withStore("sync_queue", "readwrite", (s) => s.delete(clientOperationId));
    },

    async listQueue() {
      const items = await withStore("sync_queue", "readonly", (s) => s.getAll());
      return (items || []).sort((a, b) => (b.created_at || "").localeCompare(a.created_at || ""));
    }
  };
})();
