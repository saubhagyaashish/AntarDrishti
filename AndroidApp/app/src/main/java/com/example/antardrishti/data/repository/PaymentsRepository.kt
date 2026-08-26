package com.example.antardrishti.data.repository

import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.dto.OrderCheckoutResponse
import com.example.antardrishti.data.remote.dto.SubscriptionCheckoutResponse
import kotlinx.serialization.json.Json

class PaymentsRepository(
    private val api: AntarDrishtiApi,
    json: Json,
) : RepositoryBase(json) {

    suspend fun dayPass(): Result<OrderCheckoutResponse> = safe { api.checkoutDayPass() }
    suspend fun credits(): Result<OrderCheckoutResponse> = safe { api.checkoutCredits() }
    suspend fun subscription(): Result<SubscriptionCheckoutResponse> = safe { api.checkoutSubscription() }
}