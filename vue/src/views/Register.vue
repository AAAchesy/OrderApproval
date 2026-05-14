<template>
  <el-card style="max-width:450px;margin:40px auto;padding:20px">
    <h3 style="text-align:center;margin-bottom:12px">注册新用户</h3>
    <el-form :model="form" @submit.prevent="handleRegister" label-width="80px">
      <el-form-item label="用户名">
        <el-input v-model="form.username" placeholder="请输入用户名" style="width:80%"/>
      </el-form-item>
      <el-form-item label="密码">
        <el-input type="password" v-model="form.password" placeholder="请输入密码" show-password style="width:80%" />
      </el-form-item>
      <el-form-item label="角色">
        <el-select v-model="form.role" placeholder="选择角色" style="width:80%">
          <el-option label="销售" value="sales" />
          <el-option label="生产" value="production" />
          <el-option label="仓库" value="warehouse" />
          <el-option label="财务" value="finance" />
          <el-option label="总经理" value="manager" />
          <el-option label="研发" value="rnd" />
          <el-option label="售后" value="aftersales" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="loading" style="width:70%" @click="handleRegister">注册并登录</el-button>
      </el-form-item>
      <el-form-item>
        <el-button type="text" @click="$router.push({ name: 'Login' })">返回登录</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script>
import axios from 'axios'
import { mapActions } from 'vuex'
export default {
  data(){ return { form: { username:'', password:'', role:'sales' }, loading:false } },
  methods: {
    ...mapActions('auth', ['login']),
    async handleRegister(){
      if (!this.form.username) return this.$message.error('请输入用户名')
      if (!this.form.password) return this.$message.error('请输入密码')
      this.loading = true
      try{
        await axios.post('/api/register/', { username: this.form.username, password: this.form.password, role: this.form.role })
        // after register, login via store action
        await this.login({ username: this.form.username, password: this.form.password, role: this.form.role })
        this.$router.replace({ name: 'Orders' })
      }catch(err){
        this.$message.error((err.response && err.response.data && err.response.data.error) || '注册失败')
      }finally{ this.loading = false }
    }
  }
}
</script>