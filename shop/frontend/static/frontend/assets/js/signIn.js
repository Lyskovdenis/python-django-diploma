var mix = {
    methods: {
        signIn() {
            const username = document.querySelector('#login').value
            const password = document.querySelector('#password').value

            this.postData('/api/sign-in/', JSON.stringify({ username, password }))
                .then(() => {
                    const next = new URLSearchParams(window.location.search).get('next')

                    console.log('Текущий URL:', window.location.href)
                    console.log('next =', next)

                    const safeNext =
                        next && next.startsWith('/') && !next.startsWith('//')
                            ? next
                            : '/'

                    console.log('safeNext =', safeNext)

                    location.assign(safeNext)
                })
                .catch(() => {
                    alert('Ошибка авторизации!')
                })
        },
    },
    mounted() {
    },
    data() {
        return {}
    },
}