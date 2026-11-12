const DATABASE_NAME = 'sitabia-scan-history'
const STORE_NAME = 'scans'
const DATABASE_VERSION = 1
const MAX_HISTORY_ITEMS = 20
const THUMBNAIL_MAX_SIZE = 640

function openDatabase() {
  if (!window.indexedDB) {
    return Promise.reject(new Error('Penyimpanan riwayat tidak tersedia di browser ini.'))
  }

  return new Promise((resolve, reject) => {
    const request = window.indexedDB.open(DATABASE_NAME, DATABASE_VERSION)
    request.onupgradeneeded = () => {
      const database = request.result
      if (!database.objectStoreNames.contains(STORE_NAME)) {
        database.createObjectStore(STORE_NAME, { keyPath: 'id' })
      }
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error || new Error('Database riwayat gagal dibuka.'))
    request.onblocked = () => reject(new Error('Database riwayat sedang dipakai tab lain.'))
  })
}

async function createThumbnail(file) {
  if (typeof createImageBitmap !== 'function') {
    throw new Error('Browser ini tidak mendukung pembuatan pratinjau riwayat.')
  }

  const image = await createImageBitmap(file)
  try {
    const scale = Math.min(1, THUMBNAIL_MAX_SIZE / Math.max(image.width, image.height))
    const width = Math.max(1, Math.round(image.width * scale))
    const height = Math.max(1, Math.round(image.height * scale))
    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height

    const context = canvas.getContext('2d')
    if (!context) throw new Error('Pratinjau foto tidak dapat disiapkan.')
    context.drawImage(image, 0, 0, width, height)
    return canvas.toDataURL('image/webp', 0.72)
  } finally {
    image.close()
  }
}

export async function createScanRecord(file, result) {
  return {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
    createdAt: new Date().toISOString(),
    fileName: file.name,
    image: await createThumbnail(file),
    result,
  }
}

export async function getScanHistory() {
  const database = await openDatabase()
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, 'readonly')
    const request = transaction.objectStore(STORE_NAME).getAll()
    request.onsuccess = () => {
      const records = request.result.sort(
        (first, second) => new Date(second.createdAt) - new Date(first.createdAt),
      )
      resolve(records)
    }
    request.onerror = () => reject(request.error || new Error('Riwayat tidak dapat dibaca.'))
    transaction.oncomplete = () => database.close()
    transaction.onerror = () => {
      database.close()
      reject(transaction.error || new Error('Riwayat tidak dapat dibaca.'))
    }
    transaction.onabort = () => {
      database.close()
      reject(transaction.error || new Error('Pembacaan riwayat dibatalkan.'))
    }
  })
}

export async function saveScanRecord(record) {
  const database = await openDatabase()
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, 'readwrite')
    const store = transaction.objectStore(STORE_NAME)
    const request = store.getAll()

    request.onsuccess = () => {
      const oldestFirst = request.result.sort(
        (first, second) => new Date(first.createdAt) - new Date(second.createdAt),
      )
      const excessCount = Math.max(0, oldestFirst.length - MAX_HISTORY_ITEMS + 1)
      oldestFirst.slice(0, excessCount).forEach((item) => store.delete(item.id))
      store.put(record)
    }
    request.onerror = () => reject(request.error || new Error('Riwayat tidak dapat disimpan.'))
    transaction.oncomplete = () => {
      database.close()
      resolve()
    }
    transaction.onerror = () => {
      database.close()
      reject(transaction.error || new Error('Riwayat tidak dapat disimpan.'))
    }
    transaction.onabort = () => {
      database.close()
      reject(transaction.error || new Error('Penyimpanan riwayat dibatalkan.'))
    }
  })
}

function runWriteTransaction(action) {
  return openDatabase().then((database) => new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, 'readwrite')
    action(transaction.objectStore(STORE_NAME))
    transaction.oncomplete = () => {
      database.close()
      resolve()
    }
    transaction.onerror = () => {
      database.close()
      reject(transaction.error || new Error('Perubahan riwayat gagal.'))
    }
    transaction.onabort = () => {
      database.close()
      reject(transaction.error || new Error('Perubahan riwayat dibatalkan.'))
    }
  }))
}

export function deleteScanRecord(id) {
  return runWriteTransaction((store) => store.delete(id))
}

export function clearScanHistory() {
  return runWriteTransaction((store) => store.clear())
}
