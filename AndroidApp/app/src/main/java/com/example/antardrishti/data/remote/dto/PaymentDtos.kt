package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

@Serializable
data class OrderCheckoutResponse(
    val order_id: String,
    val amount: Int,        // paise
    val currency: String,
    val key_id: String,
)

@Serializable
data class SubscriptionCheckoutResponse(
    val subscription_id: String,
    val key_id: String,
)