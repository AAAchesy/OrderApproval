<template>
  <el-container style="height:100vh">
    <el-header style="height:60px;display:flex;align-items:center;justify-content:space-between;padding:0 16px">
      <div style="font-size:18px;font-weight:700">订单审批 OA 系统</div>
      <div>
        <el-dropdown v-if="user">
          <span class="el-dropdown-link">{{ user.name }} ({{ user.role }})</span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click.native.prevent="handleLogout">退出</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </el-header>
    <el-container>
      <el-main style="padding:20px;height:calc(100vh - 60px);overflow:auto;">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script>
import { mapGetters, mapActions } from 'vuex'
export default {
  computed: {
    ...mapGetters('auth', ['user'])
  },
  methods: {
    ...mapActions('auth', ['logout']),
    async handleLogout() {
      await this.logout()
      this.$router.replace({ name: 'Login' })
    }
  }
}
</script>

<style>
html,body,#app { height: 100%; margin:0; overflow:hidden; box-sizing:border-box }
</style>
