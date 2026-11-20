var mix = {
   methods: {
      getOrders() {
         this.getData('/api/orders/')
            .then((data) => {
               this.orders = data
            })
            .catch(() => {
               console.warn('Ошибка получения истории заказов')
               this.orders = []
            })
      },
   },
   mounted() {
      this.getOrders()
   },
   data() {
      return {
         orders: [],
      }
   },
}