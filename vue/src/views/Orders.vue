<template>
  <div class="orders-container">
    <el-row :gutter="16" style="margin-bottom:10px" align="middle">
      <el-col :span="8">
        <el-input v-model="q" placeholder="搜索订单或客户" clearable />
      </el-col>
      <el-col :span="6">
        <el-select v-model="statusFilter" placeholder="状态" clearable style="width:100%">
          <el-option v-for="(label,key) in statusMap" :key="key" :label="label" :value="Number(key)" />
        </el-select>
      </el-col>
      <el-col :span="6">
        <el-button type="primary" @click="createDemo">新建示例订单</el-button>
      </el-col>
    </el-row>

    <el-card>
      <el-table :data="filtered" style="width:100%" @row-dblclick="openRow">
        <el-table-column prop="id" label="订单号" />
        <el-table-column prop="customer" label="客户" />
        <el-table-column prop="amount" label="金额" />
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">{{ statusMap[row.status] }}</template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="{ row }">
            <el-button size="small" @click="goDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script>
import { mapGetters, mapMutations, mapActions } from 'vuex'
export default {
  data(){ return { q:'', statusFilter: null } },
  computed: {
    ...mapGetters('orders', ['all']),
    statusMap() { return this.$store.state.orders.statusMap },
    filtered(){
      return this.all.filter(o=>{
        if (this.q) {
          const v = this.q.toLowerCase()
          if (!(o.id.toLowerCase().includes(v) || (o.customer && o.customer.toLowerCase().includes(v)))) return false
        }
        if (this.statusFilter !== null && this.statusFilter !== undefined) {
          return o.status === this.statusFilter
        }
        return true
      })
    }
  },
  methods: {
    goDetail(row){ this.$router.push({ name: 'OrderDetail', params: { id: row.id } }) },
    openRow(row){ this.goDetail(row) },
    ...mapActions('orders', ['transition']) ,
    createDemo(){
      const id = 'O-' + (1000 + this.all.length + 1)
      const order = { id, customer: 'Demo客户', items:[{name:'Demo',qty:1}], status:0, amount:100, history:[{by:'系统',action:'创建',status:0,time:Date.now()}] }
      this.$store.commit('orders/addOrder', order)
      this.$message.success('示例订单已创建')
    }
  }
}
</script>

<style scoped>
.orders-container { max-width: 900px; margin: 0 auto; }
.el-card { padding: 12px; }
.el-input, .el-select { width: 0%; }
</style>