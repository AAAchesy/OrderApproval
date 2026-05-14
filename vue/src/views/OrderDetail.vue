<template>
  <div>
    <el-card>
      <div style="display:flex;justify-content:space-between;align-items:center">
        <div>
          <h3>{{ order.id }} - {{ order.customer }}</h3>
          <div>金额: {{ order.amount }} | 状态: {{ statusMap[order.status] }}</div>
        </div>
        <div>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </div>

      <el-divider />
      <h4>明细</h4>
      <el-table :data="order.items" style="width:100%">
        <el-table-column prop="name" label="名称"></el-table-column>
        <el-table-column prop="qty" label="数量"></el-table-column>
      </el-table>

      <el-divider />
      <h4>审批操作</h4>
      <div style="margin-bottom:10px">
        <el-button v-for="btn in actionButtons" :key="btn.name" type="primary" size="small" @click="doAction(btn.action)">{{ btn.label }}</el-button>
      </div>

      <el-divider />
      <h4>流程记录</h4>
      <el-timeline>
        <el-timeline-item v-for="(h,idx) in order.history" :key="idx">{{ formatHistory(h) }}</el-timeline-item>
      </el-timeline>
    </el-card>
  </div>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
export default {
  data(){ return { } },
  computed: {
    ...mapGetters('orders', ['byId']),
    order(){ return this.byId(this.$route.params.id) || { items:[], history:[], status:0 } },
    statusMap(){ return this.$store.state.orders.statusMap },
    user(){ return this.$store.getters['auth/user'] },
    actionButtons() {
      const role = this.user ? this.user.role : null
      const s = this.order.status
      const buttons = []
      if (role === 'sales' && s === 0) buttons.push({ label:'提交生产', action:'submit', name:'submit' })
      if (role === 'production' && s === 1) buttons.push({ label:'生产完成', action:'produce_done', name:'produce_done' })
      if (role === 'warehouse' && s === 2) buttons.push({ label:'发货并提交财务', action:'warehouse_shipped', name:'warehouse_shipped' })
      if (role === 'finance' && s === 3) buttons.push({ label:'财务确认', action:'finance_ok', name:'finance_ok' })
      if (role === 'manager' && s === 4) buttons.push({ label:'总经理审批', action:'manager_approve', name:'manager_approve' })
      if (role === 'rnd' && s === 5) buttons.push({ label:'研发处理完成', action:'rnd_done', name:'rnd_done' })
      if (role === 'aftersales' && s === 6) buttons.push({ label:'售后完成', action:'finish', name:'finish' })
      buttons.push({ label:'驳回', action:'reject', name:'reject' })
      return buttons
    }
  },
  methods: {
    ...mapActions('orders', ['transition']),
    formatHistory(h){ const d=new Date(h.time); return `${d.toLocaleString()} - ${h.by} - ${h.action} -> ${this.statusMap[h.status]}` },
    doAction(action){ this.transition({ id: this.order.id, actionName: action }) }
  },
  watch: {
    '$store.state.orders.list': { handler(){}, deep:true }
  }
}
</script>