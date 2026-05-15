<template>
  <div>
    <el-card v-if="order">
      <div style="display:flex;justify-content:space-between;align-items:center">
        <div>
          <h3>{{ order.id }} - {{ order.customer }}</h3>
          <div>金额: {{ order.amount }} | 状态: {{ statusMap[order.status] }}</div>
          <div>地址: {{ order.address || '—' }} | 电话: {{ order.phone || '—' }} | 发货日期: {{ order.ship_date || '—' }}</div>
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
      <h4>合同附件</h4>
      <div v-if="order.attachments && order.attachments.length">
        <div v-for="(a,ai) in order.attachments" :key="ai"><a :href="a" target="_blank">{{ a }}</a></div>
      </div>
      <div v-else>无</div>

      <el-divider />
      <h4>流程记录</h4>
      <el-timeline>
        <el-timeline-item v-for="(h,idx) in order.history" :key="idx">{{ formatHistory(h) }}</el-timeline-item>
      </el-timeline>
    </el-card>
    <div v-else>
      <el-skeleton rows="4" animated />
    </div>
  </div>
</template>

<script>
import { mapActions } from 'vuex'
export default {
  data(){ return { order:null } },
  computed: {
    statusMap(){ return this.$store.state.orders.statusMap },
    user(){ return this.$store.getters['auth/user'] },
    actionButtons(){
      if (!this.order) return []
      const role = this.user && this.user.role
      const s = this.order.status
      const buttons = []
      // finance: when status==3 show approve/reject
      if (role === 'finance' && s === 3){
        buttons.push({ name:'approve', label:'审核通过', action:'finance_ok' })
        buttons.push({ name:'reject', label:'审核驳回', action:'reject' })
      }
      // manager: when status==4 show approve/reject
      if (role === 'manager' && s === 4){
        buttons.push({ name:'approve', label:'审核通过', action:'manager_approve' })
        buttons.push({ name:'reject', label:'审核驳回', action:'reject' })
      }
      return buttons
    }
  },
  methods: {
    ...mapActions('orders', ['fetchById','transition']),
    formatHistory(h){ 
      let timeStr = h.time
      if (typeof timeStr === 'number') {
        const d = new Date(timeStr * 1000)
        timeStr = d.toLocaleString()
      }
      return `${timeStr} - ${h.by} - ${h.action} -> ${this.statusMap[h.status]}` 
    },
    async doAction(action){
      if (!this.order) return
      await this.transition({ id: this.order.id, actionName: action })
      // refresh
      this.order = await this.fetchById(this.order.id)
    }
  },
  async mounted(){
    const id = this.$route.params.id
    this.order = await this.fetchById(id)
  }
}
</script>