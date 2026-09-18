package com.consentsms.app

import android.app.Application
import com.consentsms.app.data.local.AppDatabase
import com.consentsms.app.data.remote.SecureStorage

class ConsentSMSApp : Application() {

    lateinit var database: AppDatabase
        private set

    lateinit var secureStorage: SecureStorage
        private set

    override fun onCreate() {
        super.onCreate()
        instance = this
        database = AppDatabase.getInstance(this)
        secureStorage = SecureStorage(this)
    }

    companion object {
        lateinit var instance: ConsentSMSApp
            private set
    }
}
