const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000')
  .replace(/\/+$/, '')

async function readJson(response) {
  try {
    return await response.json()
  } catch {
    return null
  }
}

export async function getHealth() {
  const response = await fetch(`${API_BASE_URL}/health`)
  const body = await readJson(response)
  if (!response.ok || body?.status !== 'ok') {
    throw new Error('Backend tidak tersedia.')
  }
  return body
}

export async function predictLeaf(file) {
  const formData = new FormData()
  formData.append('file', file)

  let response
  try {
    response = await fetch(`${API_BASE_URL}/predict?with_gpt=true`, {
      method: 'POST',
      body: formData,
    })
  } catch {
    throw new Error('Tidak dapat terhubung ke backend. Pastikan API berjalan dan alamatnya benar.')
  }

  const body = await readJson(response)
  if (!response.ok) {
    const detail = typeof body?.detail === 'string' ? body.detail : 'Analisis gagal diproses oleh backend.'
    throw new Error(detail)
  }
  if (!body || typeof body.prediction?.class_name !== 'string') {
    throw new Error('Format respons backend tidak sesuai. Periksa endpoint /predict.')
  }
  return body
}
