import api from './axios'

export const sendChatMessage = (data) => api.post('/chatbot/', data)
export const getChatHistory = (sessionKey) => api.get(`/chatbot/history/${sessionKey}/`)
