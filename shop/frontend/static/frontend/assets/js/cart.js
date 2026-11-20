var mix = {
    methods: {
        submitBasket () {
            this.postData('/api/orders/create/')
                .then(({data: { orderId }}) => {
                    location.assign(`/order-detail/${orderId}/`)
                }).catch(() => {
                    console.warn('Ошибка при создании заказа')
                })
        }
    },
    mounted() {},
    data() {
        return {}
    }
}