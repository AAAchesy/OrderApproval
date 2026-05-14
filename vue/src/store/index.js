import { createStore } from 'vuex'
import axios from 'axios'

axios.defaults.withCredentials = true

const statusMap = {
  1: '待生产处理',
  2: '待仓库处理',
  3: '待财务审核',
  4: '待总经理审批',
  5: '待研发处理',
  6: '待售后跟进',
  7: '已完成',
  8: '已驳回'
}

const auth = {
  namespaced: true,
  state: () => ({ user: null, modules: [] }),
  getters: {
    isLoggedIn: (s) => !!s.user,
    user: (s) => s.user,
    modules: (s) => s.modules
  },
  mutations: {
    setUser(state, user) { state.user = user },
    setModules(state, modules) { state.modules = modules }
  },
  actions: {
    async login({ commit }, payload) {
      try {
        const res = await axios.post('/api/login/', payload)
        if (res.data && res.data.user) {
          // set user from login response first
          commit('setUser', res.data.user)
          // fetch modules after login; modules endpoint also returns the authoritative user/role
          try {
            const m = await axios.get('/api/modules/')
            if (m.data && m.data.modules) commit('setModules', m.data.modules)
            // if modules endpoint supplies user info, use it to update stored user (authoritative)
            if (m.data && m.data.user) commit('setUser', m.data.user)
          } catch (e) {
            commit('setModules', [])
          }
          return res.data.user
        }
        throw new Error((res.data && res.data.error) || '登录失败')
      } catch (err) {
        // normalize error message
        const msg = err.response && err.response.data && err.response.data.error ? err.response.data.error : (err.message || '登录失败')
        throw new Error(msg)
      }
    },

    async logout({ commit }) {
      await axios.post('/api/logout/')
      commit('setUser', null)
      commit('setModules', [])
    }
  }
}

const orders = {
  namespaced: true,
  state: () => ({
    statusMap,
    list: []
  }),
  getters: {
    all: (s) => s.list,
    byId: (s) => (id) => s.list.find(o => o.id === id)
  },
  mutations: {
    setList(state, list) { state.list = list },
    updateOrder(state, order) {
      const idx = state.list.findIndex(x=>x.id===order.id)
      if (idx !== -1) state.list.splice(idx, 1, order)
      else state.list.push(order)
    },
    addOrder(state, order) { state.list.push(order) }
  },
  actions: {
    async fetchAll({ commit }){
      const res = await axios.get('/api/orders/')
      commit('setList', res.data.orders)
      return res.data.orders
    },
    async fetchById({ commit }, id){
      const res = await axios.get(`/api/orders/${id}/`)
      return res.data.order
    },
    async create({ commit }, payload){
      // payload: { customer, amount, items }
      const res = await axios.post('/api/orders/', payload)
      if (res.data && res.data.order) commit('addOrder', res.data.order)
      return res.data.order
    },
    async update({ commit }, payload){
      // payload: { id, customer, amount, items }
      const res = await axios.post('/api/orders/update/', payload)
      if (res.data && res.data.order) commit('updateOrder', res.data.order)
      return res.data.order
    },
    async transition({ commit }, { id, actionName }){
      const res = await axios.post('/api/order/action/', { id, actionName })
      if (res.data && res.data.order) commit('updateOrder', res.data.order)
      return res.data.order
    }
  }
}

export default createStore({
  modules: { auth, orders }
})
