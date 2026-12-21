package com.voidasi.gpt

import android.content.Intent
import android.os.Bundle
import android.util.Log
import android.webkit.JavascriptInterface
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.lifecycle.lifecycleScope
import io.github.jan.supabase.SupabaseClient
import io.github.jan.supabase.auth.Auth
import io.github.jan.supabase.auth.ExternalAuthAction
import io.github.jan.supabase.auth.FlowType
import io.github.jan.supabase.auth.auth
import io.github.jan.supabase.auth.handleDeeplinks
import io.github.jan.supabase.auth.providers.Github
import io.github.jan.supabase.createSupabaseClient
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONObject

/**
 * VOIDASI GPT shell. It loads the shared chat asset in GPT mode and exposes the
 * same GitHub sign-in bridge as the VOIDAI app, so the account button works.
 */
class MainActivity : ComponentActivity() {
    private lateinit var web: WebView
    private var webPageReady = false
    private var pendingAuthError: String? = null

    private val supabase: SupabaseClient? by lazy {
        try {
            createSupabaseClient(
                BuildConfig.SUPABASE_URL,
                BuildConfig.SUPABASE_ANON_KEY
            ) {
                install(Auth) {
                    scheme = "voidai"
                    host = "auth-callback"
                    defaultExternalAuthAction = ExternalAuthAction.CustomTabs()
                    // PKCE validates the OAuth state, so a callback cannot inject
                    // a session.
                    flowType = FlowType.PKCE
                }
            }
        } catch (e: Throwable) {
            Log.e("VOIDASI", "Supabase init failed: ${redact(e.message)}")
            null
        }
    }

    private fun redact(value: Any?): String {
        var text = (value ?: "").toString()
        text = text.replace(
            Regex("(?i)([?#&](?:access_token|refresh_token|token|code|key|apikey)=)[^&\\s]+"),
            "$1[redacted]"
        )
        text = text.replace(Regex("(?i)(Bearer\\s+)[A-Za-z0-9._~+/-]{8,}"), "$1[redacted]")
        text = text.replace(
            Regex("\\beyJ[A-Za-z0-9_-]{8,}\\.[A-Za-z0-9_-]{8,}\\.[A-Za-z0-9_-]{8,}\\b"),
            "[redacted-jwt]"
        )
        return text.take(500)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        web = WebView(this).apply {
            setBackgroundColor(0xFF050505.toInt())
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            settings.cacheMode = WebSettings.LOAD_DEFAULT
            addJavascriptInterface(bridge(), "Android")
            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, url: String?) {
                    super.onPageFinished(view, url)
                    webPageReady = true
                    pendingAuthError?.let { message ->
                        pendingAuthError = null
                        sendAuthError(message)
                    }
                }
            }
        }
        setContentView(web)
        web.loadUrl("file:///android_asset/index.html?gpt=1")
        handleIntent(intent)
    }

    private fun bridge() = object {
        @JavascriptInterface
        fun signInWithGitHub() {
            runOnUiThread {
                val client = supabase
                if (client == null) {
                    sendAuthError("Supabase unavailable")
                    return@runOnUiThread
                }
                lifecycleScope.launch {
                    try {
                        client.auth.signInWith(Github)
                    } catch (e: Exception) {
                        sendAuthError(e.message ?: "sign-in failed")
                    }
                }
            }
        }

        @JavascriptInterface
        fun signOut() {
            runOnUiThread {
                val client = supabase ?: return@runOnUiThread
                lifecycleScope.launch {
                    try {
                        client.auth.signOut()
                        web.evaluateJavascript("window.onSignedOut && window.onSignedOut()", null)
                    } catch (e: Exception) {
                        sendAuthError(e.message ?: "sign-out failed")
                    }
                }
            }
        }

        @JavascriptInterface
        fun getCurrentUser(): String {
            val client = supabase ?: return ""
            val user = client.auth.currentUserOrNull() ?: return ""
            return user.email ?: user.id ?: ""
        }

        @JavascriptInterface
        fun getUserName(): String {
            val client = supabase ?: return ""
            val user = client.auth.currentUserOrNull() ?: return ""
            val meta = user.userMetadata
            return meta?.get("user_name")?.toString()?.trim('"')
                ?: meta?.get("name")?.toString()?.trim('"')
                ?: ""
        }

        @JavascriptInterface
        fun getUserId(): String {
            val client = supabase ?: return ""
            return client.auth.currentUserOrNull()?.id ?: ""
        }

        @JavascriptInterface
        fun getAccessToken(): String {
            val client = supabase ?: return ""
            return client.auth.currentSessionOrNull()?.accessToken ?: ""
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIntent(intent)
    }

    private fun handleIntent(intent: Intent?) {
        val callback = intent ?: return
        val data = callback.data?.toString() ?: return
        if (!data.startsWith("voidai://auth-callback")) return

        if (data.contains("error=")) {
            sendAuthError(redact(data))
            return
        }

        val client = supabase ?: run {
            sendAuthError("Supabase unavailable")
            return
        }

        lifecycleScope.launch {
            // The SDK validates the PKCE code and OAuth state. Never import
            // tokens from the callback URL directly.
            try {
                withTimeoutOrNull(15000) { client.handleDeeplinks(callback) }
            } catch (e: Throwable) {
                Log.w("VOIDASI", "handleDeeplinks failed: ${redact(e.message)}")
            }

            // PKCE exchange can finish just after the callback intent is handled.
            var user = client.auth.currentUserOrNull()
            var attempts = 0
            while (user == null && attempts < 12) {
                delay(150L)
                user = client.auth.currentUserOrNull()
                attempts++
            }
            var email = user?.email ?: ""
            val name = user?.userMetadata?.let { meta ->
                meta["user_name"]?.toString()?.trim('"') ?: meta["name"]?.toString()?.trim('"')
            } ?: ""
            if (email.isEmpty()) email = user?.id ?: ""
            if (email.isEmpty()) {
                sendAuthError("sign-in did not return a user")
                return@launch
            }
            fireSignedIn(email, name)
        }
    }

    private fun fireSignedIn(email: String, name: String) {
        if (!webPageReady) return
        web.evaluateJavascript(
            "window.onSignedIn && window.onSignedIn(${JSONObject.quote(email)}, ${JSONObject.quote(name)})",
            null
        )
    }

    private fun sendAuthError(message: String) {
        if (!webPageReady) {
            pendingAuthError = message
            return
        }
        val safe = JSONObject.quote(redact(message.replace("\n", " ")))
        web.evaluateJavascript("window.onAuthError && window.onAuthError($safe)", null)
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (web.canGoBack()) web.goBack() else super.onBackPressed()
    }
}
