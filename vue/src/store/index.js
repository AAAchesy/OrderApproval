import { createStore } from 'vuex'

const statusMap = {
  0: '草稿',
  1: '待生产处理',
  2: '待仓库处理',
  3: '待财务审核',
  4: '待总经理审批',
  5: '待研发处理',
  6: '待售后跟进',
  7: '已完成',
  8: '已驳回'
}

const roleAllowed = {
  sales: [0],
  production: [1],
  warehouse: [2],
  finance: [3],
  manager: [4],
  rnd: [5],
  aftersales: [6]
}

const auth = {
  namespaced: true,
  state: () => ({ user: null }),
  getters: {
    isLoggedIn: (s) => !!s.user,
    user: (s) => s.user
  },
  mutations: {
    setUser(state, user) { state.user = user }
  },
  actions: {
    login({ commit }, payload) {
      // simple mock login
      commit('setUser', { name: payload.username, role: payload.role })
    },
    logout({ commit }) { commit('setUser', null) }
  }
}

const orders = {
  namespaced: true,
  state: () => ({
    statusMap,
    list: [
      { id: 'O-1001', customer: '客户A', items: [{name:'产品X', qty:10}], status: 0, amount: 1200, history: [{by:'系统',action:'创建',status:0, time: Date.now()}] },
      { id: 'O-1002', customer: '客户B', items: [{name:'产品Y', qty:5}], status: 1, amount: 600, history: [{by:'系统',action:'创建',status:1, time: Date.now()}] }
    ]
  }),
  getters: {
    all: (s) => s.list,
    byId: (s) => (id) => s.list.find(o => o.id === id)
  },
  mutations: {
    updateOrder(state, { id, patch }) {
      const o = state.list.find(x=>x.id===id)
      if (o) Object.assign(o, patch)
    },
    pushHistory(state, { id, entry }) {
      const o = state.list.find(x=>x.id===id)
      if (o) o.history.push(entry)
    },
    addOrder(state, order) { state.list.push(order) }
  },
  actions: {
    transition({ commit, state, rootGetters }, { id, actionName }) {
      // simple state machine based on actionName
      const order = state.list.find(o=>o.id===id)
      const user = rootGetters['auth/user']
      if (!order) return
      const time = Date.now()
      // mapping some example actions
      let nextStatus = null
      if (actionName === 'submit') nextStatus = 1
      if (actionName === 'produce_done') nextStatus = 2
      if (actionName === 'warehouse_shipped') nextStatus = 3
      if (actionName === 'finance_ok') nextStatus = 4
      if (actionName === 'manager_approve') nextStatus = 5
      if (actionName === 'rnd_done') nextStatus = 6
      if (actionName === 'finish') nextStatus = 7
      if (actionName === 'reject') nextStatus = 8

      if (nextStatus !== null) {
        commit('updateOrder', { id, patch: { status: nextStatus } })
        commit('pushHistory', { id, entry: { by: user ? user.name : '未知', action: actionName, status: nextStatus, time } })
      }
    }
  }
}

export default createStore({
  modules: { auth, orders }
})
