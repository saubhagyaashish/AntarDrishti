package com.example.antardrishti.data.remote

import android.content.Context
import android.net.Uri
import okhttp3.MediaType
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.RequestBody
import okio.BufferedSink
import okio.IOException
import okio.source

/**
 * Streams a content [Uri] (e.g. a photo-picker result) into an OkHttp [RequestBody]
 * without buffering the whole file into memory.
 */
class ContentUriRequestBody(
    context: Context,
    private val uri: Uri,
) : RequestBody() {

    private val resolver = context.contentResolver
    private val mime: MediaType? = resolver.getType(uri)?.toMediaType()

    override fun contentType(): MediaType? = mime

    override fun writeTo(sink: BufferedSink) {
        resolver.openInputStream(uri)?.use { input ->
            sink.writeAll(input.source())
        } ?: throw IOException("Could not open input stream for $uri")
    }
}

object MultipartHelper {
    /** Builds a `file` multipart part from a content [uri], named with a timestamp. */
    fun imagePart(context: Context, uri: Uri, partName: String = "file"): MultipartBody.Part {
        val body = ContentUriRequestBody(context, uri)
        val ext = body.contentType()?.subtype?.takeIf { it.isNotBlank() } ?: "jpeg"
        val filename = "upload_${System.currentTimeMillis()}.$ext"
        return MultipartBody.Part.createFormData(partName, filename, body)
    }
}