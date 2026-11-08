var mix = {
   methods: {
      signIn() {
         const username = document.querySelector('#login').value
         const password = document.querySelector('#password').value

         this.postData('/api/sign-in/', JSON.stringify({ username, password }))
            .then(() => {
               location.assign('/')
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