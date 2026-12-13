import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 7000,
})

export const getRecommendations = async (userId) =>
  (await api.get(`/recommendations/${userId}`, { params: { n: 8 } })).data

export const getFilteredRecommendations = async (userId, filters = {}) =>
  (await api.get(`/recommendations/${userId}`, { params: { n: 8, ...filters } })).data

export const getTrending = async () =>
  (await api.get('/trending', { params: { n: 8 } })).data

export const getSimilar = async (productId) =>
  (await api.get(`/similar/${productId}`, { params: { n: 8 } })).data

export const getProduct = async (productId) =>
  (await api.get(`/products/${productId}`)).data

export const searchProducts = async (search) =>
  (await api.get('/products', { params: { search, per_page: 12 } })).data

export const signup = async (payload) => (await api.post('/auth/signup', payload)).data
export const login = async (payload) => (await api.post('/auth/login', payload)).data
export const updatePreferences = async (userId, preferences) =>
  (await api.put(`/auth/${userId}/preferences`, preferences)).data

export const logInteraction = async (payload) =>
  (await api.post('/interactions', payload)).data
