<template>
  <div class="orders-container">
    <el-row :gutter="16">
      <el-col :span="4">
        <el-menu default-active="" class="el-menu-vertical-demo" @select="selectModule">
          <el-menu-item index="all" v-if="!modules || modules.length===0">全部模块</el-menu-item>
          <el-menu-item v-for="m in modules" :key="m.id" :index="m.id">{{ m.name }}</el-menu-item>
        </el-menu>
      </el-col>

      <el-col :span="20">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
          <div style="display:flex;gap:12px;align-items:center">
            <el-input v-model="q" placeholder="搜索订单或客户" clearable style="width:260px" />
            <el-select v-model="statusFilter" placeholder="状态" clearable style="width:140px">
              <el-option v-for="(label,key) in statusMap" :key="key" :label="label" :value="Number(key)" />
            </el-select>
            <el-button v-if="(user && user.role==='sales')" type="primary" @click="createDemo">工单录入</el-button>
          </div>
        </div>

        <!-- create dialog -->
        <el-dialog title="工单录入" :visible.sync="createDialog">
          <el-form :model="newOrder" label-width="80px">
            <el-form-item label="客户">
              <el-input v-model="newOrder.customer" />
            </el-form-item>
            <el-form-item label="金额">
              <el-input v-model.number="newOrder.amount" type="number" />
            </el-form-item>
            <el-form-item label="项目">
              <el-input v-model="newOrder.itemsStr" placeholder="格式: 名称1:数量,名称2:数量 (可选)" />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="createDialog=false">取消</el-button>
            <el-button type="primary" @click="submitCreate">提交</el-button>
          </template>
        </el-dialog>

        <el-card>
          <div style="margin-bottom:10px">
            <span style="margin-left:12px;color:#666" v-if="currentModule">{{ currentModule.content }}</span>
          </div>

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
      </el-col>
    </el-row>
  </div>
</template>

<script>
import axios from 'axios'
import { mapGetters, mapActions } from 'vuex'
export default {
  data(){ return { q:'', statusFilter: null, selectedModule:null, createDialog:false, newOrder:{ customer:'', amount:0, items:[], itemsStr:'' } } },
  computed: {
    ...mapGetters('orders', ['all']),
    statusMap() { return this.$store.state.orders.statusMap },
    modules(){ return this.$store.getters['auth/modules'] },
    user(){ return this.$store.getters['auth/user'] },
    currentModule(){
      if (!this.modules) return null
      return this.modules.find(m=>m.id===this.selectedModule) || (this.modules.length?this.modules[0]:null)
    },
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
    async goDetail(row){
      // perform auto-transition for roles that simply advance on "查看"
      const user = this.$store.getters['auth/user']
      const role = user && user.role
      const autoByRole = {
        'production': { from:1, action:'produce_done' },
        'warehouse': { from:2, action:'warehouse_shipped' },
        'rnd': { from:5, action:'rnd_done' },
        'aftersales': { from:6, action:'finish' }
      }
      const opt = autoByRole[role]
      if (opt && row.status === opt.from){
        try{
          await this.transition({ id: row.id, actionName: opt.action })
          this.$message.success('状态已自动推进')
        } catch(e){
          this.$message.error('自动推进失败')
        }
      }
      this.$router.push({ name: 'OrderDetail', params: { id: row.id } })
    },
    openRow(row){ this.goDetail(row) },
    ...mapActions('orders', ['fetchAll','transition','create']),
    async createDemo(){
      // open dialog for real creation
      this.createDialog = true
    },
    async submitCreate(){
      try{
        // parse itemsStr if provided: "名:qty,名2:qty2"
        let items = []
        if (this.newOrder.items && this.newOrder.items.length) items = this.newOrder.items
        else if (this.newOrder.itemsStr){
          try{
            items = this.newOrder.itemsStr.split(',').map(s=>{
              const [name,qty] = s.split(':').map(x=>x && x.trim())
              return { name: name || '产品', qty: Number(qty) || 1 }
            })
          } catch(e){ items = [{name:'产品', qty:1}] }
        } else {
          items = [{name:'产品', qty:1}]
        }
        const created = await this.create({ customer: this.newOrder.customer, amount: this.newOrder.amount, items })
        this.createDialog = false
        this.newOrder = { customer:'', amount:0, items:[], itemsStr:'' }
        this.$message.success('工单已提交，进入待生产处理')
        await this.fetchAll()
      } catch(e){
        this.$message.error('提交失败')
      }
    },

    async selectModule(mid){
      this.selectedModule = mid
      await this.fetchAll()
    },
    async doDefaultAction(row){
      // call a default action via unified API - here we map per module to an action
      let action = 'submit'
      // choose a reasonable action per status
      if (row.status === 0) action = 'submit'
      else if (row.status === 1) action = 'produce_done'
      else if (row.status === 2) action = 'warehouse_shipped'
      else if (row.status === 3) action = 'finance_ok'
      else if (row.status === 4) action = 'manager_approve'
      else if (row.status === 5) action = 'rnd_done'
      else if (row.status === 6) action = 'finish'
      else if (row.status === 8) { this.$message.info('订单已被驳回'); return }
      try{
        const updated = await this.transition({ id: row.id, actionName: action })
        this.$message.success('操作已提交')
      } catch(e){
        this.$message.error('操作失败')
      }
    }
  },
  mounted(){
    this.fetchAll()
    if (!this.modules || this.modules.length===0){
      axios.get('/api/modules/').then(r=>{
        this.$store.commit('auth/setModules', r.data.modules)
        if (r.data.modules && r.data.modules.length) this.selectedModule = r.data.modules[0].id
      }).catch(()=>{})
    } else if (this.modules && this.modules.length) this.selectedModule = this.modules[0].id
  }
}
</script>

<style scoped>
.orders-container { max-width: 900px; margin: 0 auto; }
.el-card { padding: 12px; }
.el-input, .el-select { width: 100%; }
</style> 