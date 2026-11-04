var mix = {
   methods: {
      signUp() {
         const name = document.querySelector('#name').value.trim()
         const username = document.querySelector('#login').value.trim()
         const password = document.querySelector('#password').value

         console.log('SIGN-UP DATA:', { name, username, password })

         this.postData('/api/sign-up/', {
            name,
            username,
            password,
         })
            .then(({ data, status }) => {
               location.assign(`/`)
            })
            .catch((error) => {
               console.warn('Ошибка регистрации:', error)
               alert('Ошибка регистрации. Проверьте данные.')
            })
      },
   },
   mounted() {
   },
   data() {
      return {}
   },
}