import os
def w(p, s):
    p = 'app-src/' + p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s.strip() + '\n')

w('settings.gradle', '''
pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
include ':app'
''')
w('gradle.properties', 'org.gradle.jvmargs=-Xmx2g')
w('build.gradle', '''
plugins {
  id 'com.android.application' version '8.5.2' apply false
  id 'org.jetbrains.kotlin.android' version '1.9.24' apply false
}
''')
w('app/build.gradle', '''
plugins { id 'com.android.application'; id 'org.jetbrains.kotlin.android' }
android {
  namespace 'com.akhil.ashboard'
  compileSdk 34
  defaultConfig {
    applicationId 'com.akhil.ashboard'
    minSdk 26
    targetSdk 34
    versionCode((System.getenv('GITHUB_RUN_NUMBER') ?: '1') as int)
    versionName '1.0'
  }
  signingConfigs { debug {
    storeFile file('../../signing.jks'); storePassword 'ashboard'; keyAlias 'ash'; keyPassword 'ashboard'
  } }
  buildTypes { debug { debuggable false; minifyEnabled true; proguardFiles getDefaultProguardFile('proguard-android-optimize.txt') } }
  compileOptions { sourceCompatibility JavaVersion.VERSION_17; targetCompatibility JavaVersion.VERSION_17 }
  kotlinOptions { jvmTarget = '17' }
}
''')
w('app/src/main/AndroidManifest.xml', '''
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
  <uses-permission android:name="android.permission.RECORD_AUDIO"/>
  <queries><intent><action android:name="android.speech.RecognitionService"/></intent></queries>
  <application android:label="Ashboard" android:icon="@drawable/ic">
    <activity android:name=".Setup" android:exported="true" android:theme="@android:style/Theme.DeviceDefault.NoActionBar">
      <intent-filter>
        <action android:name="android.intent.action.MAIN"/>
        <category android:name="android.intent.category.LAUNCHER"/>
      </intent-filter>
    </activity>
    <service android:name=".Ime" android:exported="true" android:permission="android.permission.BIND_INPUT_METHOD">
      <intent-filter><action android:name="android.view.InputMethod"/></intent-filter>
      <meta-data android:name="android.view.im" android:resource="@xml/method"/>
    </service>
  </application>
</manifest>
''')
w('app/src/main/res/xml/method.xml', '<input-method xmlns:android="http://schemas.android.com/apk/res/android" android:settingsActivity="com.akhil.ashboard.Setup"/>')
w('app/src/main/res/drawable/ic.xml', '''
<vector xmlns:android="http://schemas.android.com/apk/res/android" xmlns:aapt="http://schemas.android.com/aapt" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48">
  <path android:pathData="M14,0H34Q48,0 48,14V34Q48,48 34,48H14Q0,48 0,34V14Q0,0 14,0Z">
    <aapt:attr name="android:fillColor"><gradient android:startX="0" android:startY="0" android:endX="48" android:endY="48" android:startColor="#8B7BFF" android:endColor="#FF6FA8"/></aapt:attr>
  </path>
  <path android:fillColor="#40FFFFFF" android:strokeColor="#90FFFFFF" android:strokeWidth="1" android:pathData="M16,8H32Q40,8 40,16V32Q40,40 32,40H16Q8,40 8,32V16Q8,8 16,8Z"/>
  <path android:strokeColor="#FFFFFF" android:strokeWidth="3.5" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M15,33L24,15L33,33M20,28Q24,31 28,28"/>
</vector>
''')

J = 'app/src/main/java/com/akhil/ashboard/'
w(J+'Art.kt', r'''
package com.akhil.ashboard
import android.content.Context
import android.graphics.BitmapFactory
object Art {
  const val COUNT = 16
  fun bitmap(c: Context, id: Int) = runCatching { c.assets.open("photos/$id.jpg").use { BitmapFactory.decodeStream(it) } }.getOrNull()
}
''')

w(J+'Setup.kt', r'''
package com.akhil.ashboard
import android.app.*
import android.content.Intent
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.provider.Settings
import android.view.*
import android.view.inputmethod.InputMethodManager
import android.widget.*
import java.io.File

class Setup : Activity() {
  private val ink = 0xff1c1b22.toInt()
  private val soft = 0xff77747f.toInt()
  private val accent = 0xff5b5bd6.toInt()
  private val p by lazy { getSharedPreferences("ash", MODE_PRIVATE) }
  private lateinit var page: LinearLayout
  private lateinit var scroll: ScrollView
  private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
  private fun shape(color: Int, r: Int) = GradientDrawable().apply { setColor(color); cornerRadius = dp(r).toFloat() }
  private fun text(t: String, size: Float, color: Int = ink, bold: Boolean = false) = TextView(this).apply {
    text = t; textSize = size; setTextColor(color); if (bold) typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
  }
  private fun add(v: View, gap: Int = 12) {
    page.addView(v, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(gap) })
    v.alpha = 0f; v.translationY = dp(24).toFloat()
    v.animate().alpha(1f).translationY(0f).setStartDelay(page.childCount * 35L).setDuration(380).start()
  }
  private fun card(title: String, sub: String, tap: (() -> Unit)? = null): LinearLayout {
    val row = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL; background = shape(-1, 22); setPadding(dp(20), dp(16), dp(16), dp(16)); elevation = dp(2).toFloat() }
    val words = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; addView(text(title, 16f, ink, true)); addView(text(sub, 13f, soft)) }
    row.addView(words, LinearLayout.LayoutParams(0, -2, 1f))
    if (tap != null) {
      row.addView(text("›", 24f, accent))
      row.setOnClickListener { row.animate().scaleX(.96f).scaleY(.96f).setDuration(90).withEndAction { row.animate().scaleX(1f).scaleY(1f).start(); tap() }.start() }
    }
    add(row); return row
  }
  private fun toggle(key: String, title: String, sub: String, def: Boolean = true) {
    val sw = Switch(this).apply { isChecked = p.getBoolean(key, def); setOnCheckedChangeListener { _, on -> p.edit().putBoolean(key, on).apply() } }
    card(title, sub).addView(sw)
  }
  private fun slider(key: String, title: String, min: Int, max: Int, def: Int, unit: String) {
    val label = text("$title  ${p.getInt(key, def)}$unit", 15f, ink, true)
    val bar = SeekBar(this).apply {
      this.max = max - min; progress = p.getInt(key, def) - min
      setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
        override fun onProgressChanged(s: SeekBar, v: Int, user: Boolean) { p.edit().putInt(key, v + min).apply(); label.text = "$title  ${v + min}$unit" }
        override fun onStartTrackingTouch(s: SeekBar) {}
        override fun onStopTrackingTouch(s: SeekBar) {}
      })
    }
    add(LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; background = shape(-1, 22); setPadding(dp(20), dp(16), dp(20), dp(16)); addView(label); addView(bar) })
  }
  override fun onCreate(b: Bundle?) {
    super.onCreate(b)
    page = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(48), dp(20), dp(24)) }
    scroll = ScrollView(this).apply { addView(page); isVerticalScrollBarEnabled = false }
    val nav = LinearLayout(this).apply { background = shape(-1, 30); setPadding(dp(6), dp(6), dp(6), dp(6)); elevation = dp(10).toFloat() }
    val tabs = listOf("Home", "Themes", "Settings").map { text(it, 14f, soft, true).apply { gravity = Gravity.CENTER; setPadding(0, dp(14), 0, dp(14)) } }
    fun show(i: Int) {
      tabs.forEachIndexed { n, t -> t.setTextColor(if (n == i) -1 else soft); t.background = if (n == i) shape(accent, 24) else null }
      page.removeAllViews(); scroll.scrollTo(0, 0)
      when (i) { 0 -> home(); 1 -> themes(); else -> settings() }
    }
    tabs.forEachIndexed { i, t -> nav.addView(t, LinearLayout.LayoutParams(0, -2, 1f)); t.setOnClickListener { show(i) } }
    setContentView(LinearLayout(this).apply {
      orientation = LinearLayout.VERTICAL; setBackgroundColor(0xfff4f3f8.toInt())
      addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
      addView(nav, LinearLayout.LayoutParams(-1, -2).apply { setMargins(dp(16), 0, dp(16), dp(16)) })
    })
    window.statusBarColor = 0xfff4f3f8.toInt()
    window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
    show(0)
    if (intent.hasExtra("mic")) mic()
  }
  private fun mic() = requestPermissions(arrayOf(android.Manifest.permission.RECORD_AUDIO), 2)
  private fun home() {
    add(ImageView(this).apply { setImageResource(R.drawable.ic) ; adjustViewBounds = true; maxHeight = dp(84); scaleType = ImageView.ScaleType.FIT_START })
    add(text("Ashboard", 36f, ink, true), 2)
    add(text("Make typing feel like yours.", 16f, soft), 24)
    card("Turn it on", "Enable Ashboard in system settings") { startActivity(Intent(Settings.ACTION_INPUT_METHOD_SETTINGS)) }
    card("Make it your keyboard", "Switch from your current one") { getSystemService(InputMethodManager::class.java).showInputMethodPicker() }
    card("Voice typing", "Allow the microphone") { mic() }
    add(EditText(this).apply { hint = "Try your keyboard here"; background = shape(-1, 22); setPadding(dp(20), dp(18), dp(20), dp(18)); setTextColor(ink); setHintTextColor(soft) })
  }
  private fun themes() {
    add(text("Themes", 30f, ink, true))
    fun pick(wall: Int, theme: Int) {
      File(filesDir, "bg.jpg").delete()
      p.edit().putInt("wall", wall).putInt("theme", theme).apply()
      Toast.makeText(this, "Applied", Toast.LENGTH_SHORT).show()
    }
    card("Your photo", "Pick from Gallery or files") { startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE), 1) }
    listOf("Iris", "Lagoon", "Peach", "Midnight", "Cloud").forEachIndexed { i, n -> card(n, "Colour glow") { pick(-1, i) } }
    (0 until Art.COUNT).chunked(2).forEach { pair ->
      val row = LinearLayout(this)
      pair.forEach { id ->
        val tile = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(4), 0, dp(4), 0) }
        tile.addView(ImageView(this).apply { setImageBitmap(Art.bitmap(this@Setup, id)); adjustViewBounds = true; background = shape(-1, 20); clipToOutline = true; setOnClickListener { pick(id, 0) } })
        tile.addView(text("Photo ${id + 1}", 13f, soft))
        row.addView(tile, LinearLayout.LayoutParams(0, -2, 1f))
      }
      add(row)
    }
  }
  private fun settings() {
    add(text("Settings", 30f, ink, true))
    card("Languages", "Hold the spacebar to switch") { languages() }
    card("Text shortcuts", "One per line, like omw=On my way") {
      val box = EditText(this).apply { setText(p.getString("shortcuts", "")); minLines = 4 }
      AlertDialog.Builder(this).setTitle("Shortcuts").setView(box).setPositiveButton("Save") { _, _ -> p.edit().putString("shortcuts", box.text.toString()).apply() }.show()
    }
    fun cycle(key: String, title: String, names: List<String>) {
      lateinit var row: LinearLayout
      row = card(title, names[p.getInt(key, 0)]) {
        val next = (p.getInt(key, 0) + 1) % names.size
        p.edit().putInt(key, next).apply()
        ((row.getChildAt(0) as LinearLayout).getChildAt(1) as TextView).text = names[next]
      }
    }
    cycle("style", "Key style", listOf("Glass", "Solid", "Outline", "Borderless"))
    cycle("font", "Key font", listOf("Clean", "Serif", "Mono", "Casual"))
    cycle("onehand", "One-handed mode", listOf("Off", "Left", "Right"))
    slider("opacity", "Key opacity", 30, 100, 100, "%")
    slider("letters", "Letter size", 80, 130, 100, "%")
    slider("gap", "Key spacing", 1, 6, 3, "")
    card("Shortcut bar", "Choose the buttons above your keys") {
      val ids = listOf("emoji", "clip", "edit", "mic", "theme", "onehand", "numrow", "incognito", "settings", "hide")
      val names = arrayOf("Emoji", "Clipboard", "Text editing", "Voice", "Theme", "One-handed", "Number row", "Incognito", "Settings", "Hide")
      val on = p.getStringSet("tools", setOf("emoji", "clip", "edit", "mic", "theme", "settings", "hide"))!!.toMutableSet()
      AlertDialog.Builder(this).setTitle("Shortcut bar")
        .setMultiChoiceItems(names, BooleanArray(ids.size) { ids[it] in on }) { _, i, c -> if (c) on.add(ids[i]) else on.remove(ids[i]) }
        .setPositiveButton("Save") { _, _ -> p.edit().putStringSet("tools", on).apply() }.show()
    }
    card("Comma key", "Tap to pick what sits beside space") {
      val options = arrayOf(",", "@", "/", "?", "!", "-", "'")
      AlertDialog.Builder(this).setItems(options) { _, i -> p.edit().putString("comma", options[i]).apply() }.show()
    }
    slider("height", "Keyboard height", 85, 120, 100, "%")
    slider("radius", "Key roundness", 4, 23, 13, "")
    slider("hold", "Long press delay", 200, 600, 350, " ms")
    val fxNames = listOf("Off", "Ripple", "Sparkle", "Confetti")
    lateinit var fxCard: LinearLayout
    fxCard = card("Touch effect", fxNames[p.getInt("effect", 1)]) {
      val next = (p.getInt("effect", 1) + 1) % 4
      p.edit().putInt("effect", next).apply()
      ((fxCard.getChildAt(0) as LinearLayout).getChildAt(1) as TextView).text = fxNames[next]
    }
    toggle("numrow", "Number row", "Digits above the letters", false)
    toggle("popup", "Key pop-up", "Preview the letter you press")
    toggle("swipe", "Swipe typing", "Glide across letters")
    toggle("suggest", "Suggestions", "Words and quick maths")
    toggle("auto", "Autocorrect", "Backspace undoes a fix")
    toggle("caps", "Auto-capitalise", "Start sentences with capitals")
    toggle("period", "Double-space full stop", "Tap space twice")
    toggle("vibe", "Vibration", "A light tap on each key")
    toggle("sound", "Key sound", "System key click", false)
  }
  private fun languages() {
    val all = assets.open("langs.txt").bufferedReader().readLines().map { it.split("|") }
    val on = p.getStringSet("langs", setOf("en", "hi", "bn", "as"))!!.toMutableSet()
    AlertDialog.Builder(this).setTitle("Languages")
      .setMultiChoiceItems(all.map { it[1] }.toTypedArray(), BooleanArray(all.size) { all[it][0] in on }) { _, i, c -> if (c) on.add(all[i][0]) else on.remove(all[i][0]) }
      .setPositiveButton("Save") { _, _ -> p.edit().putStringSet("langs", on).apply() }.show()
  }
  override fun onActivityResult(req: Int, res: Int, data: Intent?) {
    val uri = data?.data ?: return
    contentResolver.openInputStream(uri)?.use { input -> File(filesDir, "bg.jpg").outputStream().use { input.copyTo(it) } }
    Toast.makeText(this, "Photo applied", Toast.LENGTH_SHORT).show()
  }
}
''')

w(J+'Ime.kt', r'''
package com.akhil.ashboard
import android.content.ClipboardManager
import android.inputmethodservice.InputMethodService
import android.view.KeyEvent
import android.view.View
import android.view.inputmethod.EditorInfo

class Ime : InputMethodService() {
  private var board: Board? = null
  private var undo: Pair<String, String>? = null
  override fun onCreateInputView(): View { return Board(this).also { board = it } }
  override fun onStartInputView(info: EditorInfo?, restarting: Boolean) {
    super.onStartInputView(info, restarting)
    val number = (info?.inputType ?: 0) and 15 in 2..4
    undo = null
    board?.start(if (number) 1 else 0)
    caps()
  }
  override fun onUpdateSelection(a: Int, b: Int, c: Int, d: Int, e: Int, f: Int) {
    super.onUpdateSelection(a, b, c, d, e, f); caps()
    board?.suggest(if (getSharedPreferences("ash", MODE_PRIVATE).getBoolean("incognito", false)) emptyList() else extras().ifEmpty { if (on("suggest") && smart() && word().isNotEmpty()) Words.suggest(word()) else emptyList() })
  }
  private fun caps() {
    val type = currentInputEditorInfo?.inputType ?: return
    board?.autoShift(on("caps") && (currentInputConnection?.getCursorCapsMode(type) ?: 0) != 0)
  }
  private fun smart(): Boolean {
    val t = currentInputEditorInfo?.inputType ?: return false
    return t and 15 == 1 && t and 0xff0 !in listOf(0x10, 0x20, 0x80, 0x90, 0xd0, 0xe0)
  }
  private fun before(n: Int) = currentInputConnection?.getTextBeforeCursor(n, 0)?.toString() ?: ""
  private fun word() = before(32).takeLastWhile { it.isLetter() || Character.getType(it).toByte() in listOf(Character.NON_SPACING_MARK, Character.COMBINING_SPACING_MARK) }
  private fun on(k: String) = getSharedPreferences("ash", MODE_PRIVATE).getBoolean(k, true)
  fun type(s: String) {
    undo = null
    val w = word()
    if (s in listOf(" ", ".", ",") && w.isNotEmpty() && smart() && getSharedPreferences("ash", MODE_PRIVATE).getBoolean("auto", true)) {
      Words.fix(w)?.let { currentInputConnection?.deleteSurroundingText(w.length, 0); currentInputConnection?.commitText(it + s, 1); undo = w to it + s; return }
    }
    val two = before(2)
    if (s == " " && on("period") && smart() && two.length == 2 && two[0].isLetter() && two[1] == ' ') {
      currentInputConnection?.deleteSurroundingText(1, 0); currentInputConnection?.commitText(". ", 1); return
    }
    currentInputConnection?.commitText(s, 1)
  }
  fun edit(a: String) {
    val menu = mapOf("Select all" to android.R.id.selectAll, "Copy" to android.R.id.copy, "Cut" to android.R.id.cut, "Paste" to android.R.id.paste)
    val move = mapOf("←" to 21, "→" to 22, "↑" to 19, "↓" to 20, "Home" to 122, "End" to 123)
    menu[a]?.let { currentInputConnection?.performContextMenuAction(it) }
    move[a]?.let { press(it) }
  }
  fun pick(s: String) {
    currentInputConnection?.deleteSurroundingText(word().length, 0)
    currentInputConnection?.commitText("$s ", 1); undo = null
  }
  fun swiped(s: String, upper: Boolean) {
    val gap = if (before(1).isNotEmpty() && !before(1).last().isWhitespace()) " " else ""
    currentInputConnection?.commitText(gap + if (upper) s.replaceFirstChar { it.uppercase() } else s, 1); undo = null
  }
  fun press(code: Int) = sendDownUpKeyEvents(code)
  fun delete() {
    val u = undo; undo = null
    if (u != null && before(u.second.length) == u.second) {
      currentInputConnection?.deleteSurroundingText(u.second.length, 0); currentInputConnection?.commitText(u.first, 1)
    } else press(KeyEvent.KEYCODE_DEL)
  }
  fun enter() {
    val o = currentInputEditorInfo?.imeOptions ?: 0
    val action = o and EditorInfo.IME_MASK_ACTION
    if (o and EditorInfo.IME_FLAG_NO_ENTER_ACTION == 0 && action > EditorInfo.IME_ACTION_NONE)
      currentInputConnection?.performEditorAction(action)
    else sendKeyChar('\n')
  }
  private val saver = ClipboardManager.OnPrimaryClipChangedListener {
    val clip = getSystemService(ClipboardManager::class.java).primaryClip
    val secret = clip?.description?.extras?.getBoolean("android.content.extra.IS_SENSITIVE") == true
    val t = if (clip != null && clip.itemCount > 0) clip.getItemAt(0).text?.toString()?.take(2000) else null
    if (!secret && !getSharedPreferences("ash", MODE_PRIVATE).getBoolean("incognito", false) && !t.isNullOrBlank()) {
      val p = getSharedPreferences("ash", MODE_PRIVATE)
      val old = p.getString("clips", "")!!.split('\u0001').filter { it.isNotEmpty() && it != t }
      p.edit().putString("clips", (listOf(t) + old).take(6).joinToString("\u0001")).apply()
    }
  }
  override fun onCreate() { super.onCreate(); getSystemService(ClipboardManager::class.java).addPrimaryClipChangedListener(saver) }
  override fun onDestroy() { getSystemService(ClipboardManager::class.java).removePrimaryClipChangedListener(saver); super.onDestroy() }
  private var ear: android.speech.SpeechRecognizer? = null
  fun stopVoice() { ear?.destroy(); ear = null }
  fun voice() {
    if (checkSelfPermission(android.Manifest.permission.RECORD_AUDIO) != 0) {
      startActivity(android.content.Intent(this, Setup::class.java).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK).putExtra("mic", true)); return
    }
    if (!android.speech.SpeechRecognizer.isRecognitionAvailable(this)) { board?.hear("No speech service on this phone", 0f); return }
    stopVoice(); board?.listen()
    ear = android.speech.SpeechRecognizer.createSpeechRecognizer(this).apply {
      setRecognitionListener(object : android.speech.RecognitionListener {
        private fun first(b: android.os.Bundle?) = b?.getStringArrayList(android.speech.SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
        override fun onResults(r: android.os.Bundle?) { val t = first(r); if (t.isNotEmpty()) type("$t "); board?.hear("Tap the mic to speak again", 0f) }
        override fun onPartialResults(r: android.os.Bundle?) { board?.hear(first(r), null) }
        override fun onRmsChanged(v: Float) { board?.hear(null, (v / 10f).coerceIn(0f, 1f)) }
        override fun onError(e: Int) { board?.hear("Didn't catch that. Tap the mic", 0f) }
        override fun onReadyForSpeech(b: android.os.Bundle?) {}
        override fun onBeginningOfSpeech() {}
        override fun onBufferReceived(b: ByteArray?) {}
        override fun onEndOfSpeech() {}
        override fun onEvent(t: Int, b: android.os.Bundle?) {}
      })
      startListening(android.content.Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL, "free_form")
        .putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE, getSharedPreferences("ash", MODE_PRIVATE).getString("lang", "en"))
        .putExtra(android.speech.RecognizerIntent.EXTRA_PARTIAL_RESULTS, true))
    }
  }
  override fun onFinishInputView(finishing: Boolean) { stopVoice(); super.onFinishInputView(finishing) }
  fun deleteWord() {
    val t = before(48)
    val n = t.length - t.trimEnd().dropLastWhile { !it.isWhitespace() }.length
    if (n > 0) currentInputConnection?.deleteSurroundingText(n, 0)
  }
  private fun extras(): List<String> {
    if (!smart()) return emptyList()
    Regex("(\\d+(?:\\.\\d+)?)([-+*/×÷])(\\d+(?:\\.\\d+)?)=$").find(before(40))?.let { m ->
      val (a, op, b) = m.destructured
      val x = a.toDouble(); val y = b.toDouble()
      val r = when (op) { "+" -> x + y; "-" -> x - y; "*", "×" -> x * y; else -> x / y }
      return listOf(r.toString().removeSuffix(".0"))
    }
    val lines = getSharedPreferences("ash", MODE_PRIVATE).getString("shortcuts", "")!!.lines()
    return lines.filter { it.contains("=") && it.substringBefore("=") == word() }.map { it.substringAfter("=") }
  }
  fun hide() = requestHideSelf(0)
}
''')
w(J+'Board.kt', r'''
package com.akhil.ashboard
import android.content.Context
import android.content.Intent
import android.graphics.*
import android.media.AudioManager
import android.view.*
import android.view.animation.OvershootInterpolator
import java.io.File
import kotlin.math.cos
import kotlin.math.sin
import android.view.inputmethod.InputMethodManager
import kotlin.math.abs

class Theme(val top: String, val bottom: String, val blob: String, val text: String, val accent: String)
class Key(val code: String, val r: RectF, val hint: String = "")

class Board(private val ime: Ime) : View(ime) {
  private val themes = listOf(
    Theme("#1b1d3a", "#0d0e1c", "#ff6fa8", "#ffffff", "#8b7bff"),
    Theme("#0f2f3a", "#0a1420", "#3ad6c5", "#f2fffd", "#14b8a6"),
    Theme("#3b1f3d", "#170d1e", "#ff9a6b", "#fff6f2", "#f4657a"),
    Theme("#101012", "#000000", "#4a5568", "#ffffff", "#3b82f6"),
    Theme("#eef1fb", "#dde6f6", "#c7b8ff", "#1c1d24", "#6d5dfc"))
  private val prefs = ime.getSharedPreferences("ash", Context.MODE_PRIVATE)
  private var theme = prefs.getInt("theme", 0)
  private var d = resources.displayMetrics.density
  private val p = Paint(Paint.ANTI_ALIAS_FLAG)
  private val keys = mutableListOf<Key>()
  private var mode = 0 // 0 letters, 1 symbols, 2 more symbols, 3 emoji
  private var shift = 0 // 0 off, 1 once, 2 locked
  private var down: Key? = null
  private var pointer = -1
  private var startX = 0f
  private var startY = 0f
  private var lastX = 0f
  private var lastY = 0f
  private var used = false
  private var scroll = 0f
  private var tab = 1
  private var lastShift = 0L
  private var heard = ""
  private var level = 0f
  fun listen() { heard = "Listening…"; go(6) }
  fun hear(t: String?, v: Float?) { if (t != null) heard = t; if (v != null) level = v; invalidate() }
  private val langs = ime.assets.open("langs.txt").bufferedReader().readLines().map { it.split("|") }
  private val fx = mutableListOf<Triple<Float, Float, Long>>()
  private val lang get() = langs.firstOrNull { it[0] == prefs.getString("lang", "en") } ?: langs[0]
  private val extra get() = if (prefs.getBoolean("numrow", false)) 54 * d else 0f
  private fun gridEnd() = 210 * d + extra
  private fun nextLang() {
    val on = prefs.getStringSet("langs", setOf("en", "hi", "bn", "as"))!!
    val list = langs.map { it[0] }.filter { it in on }.ifEmpty { listOf("en") }
    prefs.edit().putString("lang", list[(list.indexOf(lang[0]) + 1) % list.size]).apply()
    shift = 0; Words.load(ime, lang[0]); anim = now(); layoutKeys()
  }
  private var sugs = listOf<String>()
  private var swiping = false
  private var trail = ""
  private val line = Path()
  fun suggest(s: List<String>) { if (s != sugs) { sugs = s; layoutKeys() } }
  private val tabs = listOf("Recent", "Faces", "Hands", "Love", "Nature", "Food", "Fun")
  private val emoji = listOf(
    "😀 😃 😄 😁 😆 😅 🤣 😂 🙂 🙃 😉 😊 😇 🥰 😍 🤩 😘 😋 😛 😜 🤪 🤗 🤭 🤫 🤔 🤐 😐 😑 😶 😏 😒 🙄 😬 😌 😔 😪 😴 😷 🤒 🤢 🤮 🥵 🥶 😵 🤯 🥳 😎 🤓 😕 😟 🙁 😮 😲 😳 🥺 😨 😰 😢 😭 😱 😖 😞 😓 😩 😫 🥱 😤 😡 😠 🤬 😈 💀 💩 🤡 👻 👽 🤖",
    "👋 🤚 ✋ 🖖 👌 🤌 🤏 ✌️ 🤞 🤟 🤘 🤙 👈 👉 👆 👇 ☝️ 👍 👎 ✊ 👊 🤛 🤜 👏 🙌 👐 🤲 🤝 🙏 ✍️ 💅 🤳 💪 👀 🧠",
    "❤️ 🧡 💛 💚 💙 💜 🖤 🤍 🤎 💔 ❣️ 💕 💞 💓 💗 💖 💘 💝 💟 💋 💯 💢 💥 💫 💦 💨",
    "🐶 🐱 🐭 🐹 🐰 🦊 🐻 🐼 🐨 🐯 🦁 🐮 🐷 🐸 🐵 🐔 🐧 🐦 🦆 🦅 🦉 🐺 🐴 🦄 🐝 🦋 🐢 🐍 🐙 🐠 🐬 🐳 🌵 🎄 🌲 🌴 🌱 🍀 🌸 🌹 🌻 🌞 🌙 ⭐ 🔥 🌈 ⛄",
    "🍎 🍊 🍋 🍌 🍉 🍇 🍓 🍒 🍑 🥭 🍍 🥥 🥑 🍅 🌽 🥕 🍞 🧀 🍗 🍔 🍟 🍕 🌭 🌮 🌯 🍜 🍝 🍣 🍛 🍚 🍦 🍩 🍪 🎂 🍰 🍫 🍬 ☕ 🍵 🥤",
    "⚽ 🏀 🏈 ⚾ 🎾 🏐 🏓 🏸 🏏 🎮 🎲 🎯 🎨 🎬 🎤 🎧 🎸 🎹 🏆 🥇 🎉 🎊 🎁 🎈 🚗 🚕 🚲 ✈️ 🚀 🏠 📱 💻 📷 💡 💰 📚 ✅ ❌ ❓ ❗")
    .map { it.split(" ") }

  private fun clips() = prefs.getString("clips", "")!!.split('\u0001').filter { it.isNotEmpty() }
  fun start(m: Int) {
    val file = File(ime.filesDir, "bg.jpg")
    photo = if (file.exists()) BitmapFactory.decodeFile(file.path, BitmapFactory.Options().apply { inSampleSize = 2 }) else prefs.getInt("wall", -1).takeIf { it >= 0 }?.let { Art.bitmap(ime, it) }
    d = resources.displayMetrics.density * prefs.getInt("height", 100) / 100f
    Words.load(ime, lang[0]); requestLayout()
    anim = now(); mode = m; theme = prefs.getInt("theme", 0); layoutKeys() }
  fun autoShift(on: Boolean) { if (lang.size < 8 && shift != 2) { shift = if (on) 1 else 0; invalidate() } }

  override fun onMeasure(w: Int, h: Int) = setMeasuredDimension(MeasureSpec.getSize(w), (272 * d + extra).toInt())
  override fun onSizeChanged(w: Int, h: Int, ow: Int, oh: Int) = layoutKeys()

  private fun row(y: Float, items: List<String>, weights: List<Float>, inset: Float = 0f, hints: String = "") {
    val gap = prefs.getInt("gap", 3) * d
    val unit = (width - 6 * d - 2 * inset) / weights.sum()
    var x = 3 * d + inset
    items.forEachIndexed { i, c ->
      val cw = unit * weights[i]
      keys.add(Key(c, RectF(x + gap, y + 4 * d, x + cw - gap, y + 50 * d), hints.getOrNull(i)?.toString() ?: ""))
      x += cw
    }
  }
  private fun chars(y: Float, s: String, hints: String = "", inset: Float = 0f) =
    row(y, s.map { it.toString() }, List(s.length) { 1f }, inset, hints)

  private fun layoutKeys() {
    if (width == 0) return
    keys.clear()
    val h = 54 * d; val y = 48 * d + extra
    val bar = if (mode == 3) tabs.map { "tab:$it" } else if (mode == 0 && sugs.isNotEmpty()) sugs.map { "sug:$it" } else listOf("emoji", "clip", "edit", "mic", "theme", "onehand", "numrow", "incognito", "settings", "hide").filter { it in prefs.getStringSet("tools", setOf("emoji", "clip", "edit", "mic", "theme", "settings", "hide"))!! }.ifEmpty { listOf("settings") }
    val bw = width.toFloat() / bar.size
    bar.forEachIndexed { i, c -> keys.add(Key(c, RectF(i * bw, 0f, (i + 1) * bw, 46 * d))) }
    if (extra > 0 && mode < 3) chars(48 * d, "1234567890")
    if (mode == 6) {
      row(y + 3 * h, listOf("abc", "mic", "del"), listOf(2f, 6f, 2f))
    } else if (mode == 5) {
      listOf("Select all", "Copy", "Cut", "Paste", "Home", "↑", "End", "←", "↓", "→").forEachIndexed { i, n ->
        val col = if (i < 4) i else (i - 4) % 3
        val cw = width / (if (i < 4) 4f else 3f)
        val top = y + (if (i < 4) 0 else 1 + (i - 4) / 3) * h
        keys.add(Key("e:$n", RectF(col * cw + 4 * d, top + 4 * d, (col + 1) * cw - 4 * d, top + 50 * d)))
      }
      row(y + 3 * h, listOf("abc", " ", "del"), listOf(2f, 6f, 2f))
    } else if (mode == 4) {
      clips().take(6).forEachIndexed { i, _ ->
        val x = (i % 2) * width / 2f; val top = y + (i / 2) * h
        keys.add(Key("clip:$i", RectF(x + 5 * d, top + 4 * d, x + width / 2f - 5 * d, top + 50 * d)))
      }
      row(y + 3 * h, listOf("abc", "clear", "del"), listOf(2f, 6f, 2f))
    } else if (mode == 3) {
      row(y + 3 * h, listOf("abc", " ", "del"), listOf(2f, 6f, 2f))
    } else {
      if (mode == 0) {
        val l = lang
        val o = if (shift > 0 && l.size >= 8) 5 else 2
        val r1 = l.getOrElse(o) { l[2] }
        val r2 = l.getOrElse(o + 1) { l[3] }
        chars(y, r1, if (extra == 0f && r1.first() < 'z') "1234567890" else "")
        chars(y + h, r2, if (r2.first() < 'z') "@#$&*-+()" else "", if (r2.length < r1.length) width * .04f else 0f)
      } else {
        chars(y, if (mode == 1) "1234567890" else "~`|•√π÷×¶∆")
        chars(y + h, if (mode == 1) "@#₹_&-+()/" else "£€$¢^°={}\\")
      }
      val third = when (mode) { 0 -> lang.getOrElse(if (shift > 0 && lang.size >= 8) 7 else 4) { lang[4] }; 1 -> "*\"':;!?"; else -> "%©®™✓[]" }
      val first = when (mode) { 0 -> "shift"; 1 -> "more"; else -> "sym" }
      row(y + 2 * h, listOf(first) + third.map { it.toString() } + "del", listOf(1.5f) + List(third.length) { 1f } + 1.5f)
      row(y + 3 * h, listOf(if (mode == 0) "sym" else "abc", prefs.getString("comma", ",")!!, "emoji", " ", ".", "enter"), listOf(1.5f, 1f, 1f, 4.5f, 1f, 1.5f))
    }
    val side = prefs.getInt("onehand", 0)
    if (side > 0 && mode < 3) keys.filter { it.r.top > 0 }.forEach {
      val off = if (side == 2) width * .18f else 0f
      it.r.left = off + it.r.left * .82f; it.r.right = off + it.r.right * .82f
    }
    invalidate()
  }

  private fun list(): List<String> =
    if (tab == 0) prefs.getString("recent", "")!!.split(" ").filter { it.isNotEmpty() } else emoji[tab - 1]

  private var anim = 0L
  private var flash = 0L
  private val lifted = HashMap<String, Long>()
  private var photo: Bitmap? = null
  private fun now() = android.os.SystemClock.uptimeMillis()
  private fun ease(t: Long, ms: Float): Float { val x = 1f - ((now() - t) / ms).coerceIn(0f, 1f); return 1f - x * x * x }

  private fun glass(c: Canvas, r: RectF, on: Boolean, t: Theme, radius: Float) {
    val light = Color.luminance(Color.parseColor(t.top)) > .5f
    c.save(); c.translate(r.left, r.top)
    val b = RectF(0f, 0f, r.width(), r.height())
    p.style = Paint.Style.FILL; p.color = Color.WHITE
    p.shader = LinearGradient(0f, 0f, 0f, b.height(), if (light) 0xe6ffffff.toInt() else 0x38ffffff, if (light) 0x99ffffff.toInt() else 0x12ffffff, Shader.TileMode.CLAMP)
    val style = prefs.getInt("style", 0)
    if (on) { p.shader = null; p.color = Color.parseColor(t.accent) }
    else {
      if (style == 1) { p.shader = null; p.color = if (light) Color.WHITE else 0xff2c2e3f.toInt() }
      p.alpha = prefs.getInt("opacity", 100) * 255 / 100
    }
    if (on || style < 2) c.drawRoundRect(b, radius, radius, p)
    if (on || style == 0 || style == 2) {
    p.style = Paint.Style.STROKE; p.strokeWidth = d; p.color = Color.WHITE
    p.shader = LinearGradient(0f, 0f, b.width() * .4f, b.height(), 0x90ffffff.toInt(), 0x0cffffff, Shader.TileMode.CLAMP)
    c.drawRoundRect(b, radius, radius, p)
    }
    p.shader = null; p.style = Paint.Style.FILL; c.restore()
  }

  override fun onDraw(c: Canvas) {
    val t = if (photo != null) themes[0] else themes[theme]
    val text = Color.parseColor(t.text); val accent = Color.parseColor(t.accent)
    val w = width.toFloat(); val h = height.toFloat()
    p.style = Paint.Style.FILL; p.color = Color.WHITE
    p.shader = LinearGradient(0f, 0f, w, h, Color.parseColor(t.top), Color.parseColor(t.bottom), Shader.TileMode.CLAMP)
    c.drawRect(0f, 0f, w, h, p)
    val img = photo
    if (img != null) {
      val k = maxOf(w / img.width, h / img.height)
      p.shader = null; p.alpha = (255 * ease(anim, 400f)).toInt()
      c.drawBitmap(img, null, RectF((w - img.width * k) / 2, (h - img.height * k) / 2, (w + img.width * k) / 2, (h + img.height * k) / 2), p)
      c.drawColor(0x66000000)
    } else {
      val time = now() / 2600.0
      listOf(t.blob, t.accent, t.blob).forEachIndexed { i, col ->
        val x = w * (.15f + .35f * i) + (sin(time + i * 2) * w * .12).toFloat()
        val y = h * .5f + (cos(time * .8 + i * 3) * h * .35).toFloat()
        val rgb = Color.parseColor(col) and 0xffffff
        c.save(); c.translate(x, y)
        p.shader = RadialGradient(0f, 0f, w * .36f, rgb or 0x70000000, rgb, Shader.TileMode.CLAMP)
        c.drawCircle(0f, 0f, w * .36f, p); c.restore()
      }
    }
    p.shader = null; p.alpha = 255; p.textAlign = Paint.Align.CENTER
    p.typeface = Typeface.create(listOf("sans-serif", "serif", "monospace", "casual")[prefs.getInt("font", 0)], Typeface.NORMAL)
    val e = ease(anim, 260f)
    c.saveLayerAlpha(0f, 0f, w, h, (255 * e).toInt())
    c.translate(0f, (1 - e) * 18 * d)
    if (mode == 3) {
      val cell = w / 8f
      c.save(); c.clipRect(0f, 48 * d, w, gridEnd())
      p.textSize = 27 * d; p.color = text
      list().forEachIndexed { i, em -> c.drawText(em, (i % 8 + .5f) * cell, 48 * d + (i / 8) * cell - scroll + cell * .7f, p) }
      c.restore()
    }
    if (mode == 6) {
      p.color = accent
      for (i in 0..20) {
        val tall = d * (6 + level * 54 * (.4f + .6f * Math.abs(sin(now() / 160.0 + i * .7)).toFloat()))
        val x = w / 2 + (i - 10) * 12 * d
        c.drawRoundRect(x - 3 * d, 105 * d - tall / 2, x + 3 * d, 105 * d + tall / 2, 3 * d, 3 * d, p)
      }
      p.color = text; p.textSize = 15 * d; c.drawText(heard.takeLast(40), w / 2, 175 * d, p)
    }
    if (mode == 4 && clips().isEmpty()) { p.color = text; p.textSize = 14 * d; c.drawText("Copy something and it appears here", w / 2, 128 * d, p) }
    for (k in keys) {
      val r = k.r
      val toolbar = r.top == 0f
      val press = if (k === down) .91f else lifted[k.code]?.let { .91f + .09f * OvershootInterpolator(3f).getInterpolation(((now() - it) / 220f).coerceIn(0f, 1f)) } ?: 1f
      c.save(); c.scale(press, press, r.centerX(), r.centerY())
      if (!toolbar) glass(c, r, k === down || k.code == "enter" || (k.code == "shift" && shift > 0), t, prefs.getInt("radius", 13) * d)
      else if (k === down) glass(c, RectF(r.centerX() - 22 * d, 5 * d, r.centerX() + 22 * d, 43 * d), false, t, 19 * d)
      var label = when {
        k.code.startsWith("tab:") || k.code.startsWith("sug:") -> k.code.drop(4)
        k.code.startsWith("clip:") -> clips().getOrNull(k.code.drop(5).toInt())?.replace('\n', ' ') ?: ""
        k.code == "sym" -> "?123"
        k.code == "abc" -> "ABC"
        k.code == "more" -> "=\\<"
        k.code == " " -> "‹  " + lang[1] + "  ›"
        k.code.startsWith("e:") -> k.code.drop(2)
        k.code == "clear" -> "Clear all"
        k.code.length == 1 -> if (mode == 0 && shift > 0) k.code.uppercase() else k.code
        else -> null
      }
      if (label != null) {
        p.color = if (toolbar && tabs.indexOf(label) == tab) accent else text
        p.textSize = (if (toolbar || k.code.startsWith("clip:")) 13 else if (label.length > 1) 14 else 23) * d * (if (toolbar) 1f else prefs.getInt("letters", 100) / 100f)
        val fit = p.breakText(label, true, r.width() - 10 * d, null)
        if (fit < label.length) label = label.take(maxOf(0, fit - 1)) + "…"
        if (k.code == " ") p.alpha = 120
        c.drawText(label, r.centerX(), r.centerY() + p.textSize * .35f, p)
        if (k.hint.isNotEmpty()) { p.textSize = 10 * d; p.alpha = 130; c.drawText(k.hint, r.right - 8 * d, r.top + 13 * d, p) }
      } else icon(c, k.code, r.centerX(), r.centerY(), text)
      c.restore()
    }
    c.restore()
    if (swiping) {
      p.style = Paint.Style.STROKE; p.strokeWidth = 7 * d; p.color = accent; p.alpha = 180
      p.setShadowLayer(12 * d, 0f, 0f, accent)
      c.drawPath(line, p); p.clearShadowLayer(); p.style = Paint.Style.FILL; p.alpha = 255
    }
    val f = ease(flash, 500f)
    if (f < 1f) { p.color = accent; p.alpha = (110 * (1 - f)).toInt(); c.drawCircle(w / 2, h, w * f, p); p.alpha = 255 }
    val style = prefs.getInt("effect", 1)
    fx.removeAll { now() - it.third > 450 }
    if (style > 0) fx.forEach { (x, y, at) ->
      val a = (now() - at) / 450f
      p.color = accent; p.alpha = (200 * (1 - a)).toInt()
      if (style == 1) { p.style = Paint.Style.STROKE; p.strokeWidth = 3 * d; c.drawCircle(x, y, 44 * d * a, p) }
      else for (i in 0..6) { if (style == 3) { p.color = Color.HSVToColor(floatArrayOf(i * 51f, .55f, 1f)); p.alpha = (255 * (1 - a)).toInt() }; c.drawCircle(x + cos(i * .9) .toFloat() * 46 * d * a, y + sin(i * .9).toFloat() * 46 * d * a, 4 * d * (1 - a), p) }
      p.style = Paint.Style.FILL; p.alpha = 255
    }
    down?.let { k ->
      if (prefs.getBoolean("popup", true) && !swiping && k.code.length == 1 && k.code != " " && k.r.top > 0) {
        val b = RectF(k.r.left - 9 * d, maxOf(0f, k.r.top - 58 * d), k.r.right + 9 * d, k.r.top - 3 * d)
        glass(c, b, true, t, 18 * d)
        p.color = Color.WHITE; p.textSize = 29 * d
        c.drawText(if (mode == 0 && shift > 0) k.code.uppercase() else k.code, b.centerX(), b.centerY() + 10 * d, p)
      }
    }
    if (now() - anim < 450 || now() - flash < 520 || mode == 6 || fx.isNotEmpty() || lifted.values.any { now() - it < 240 }) postInvalidateOnAnimation()
    else postInvalidateDelayed(40)
  }

  // Hand-drawn line icons on a 24x24 grid
  private fun icon(c: Canvas, name: String, x: Float, y: Float, color: Int) {
    c.save(); c.translate(x - 11 * d, y - 11 * d); c.scale(d * .92f, d * .92f)
    p.style = Paint.Style.STROKE; p.strokeWidth = 2f; p.strokeCap = Paint.Cap.ROUND; p.strokeJoin = Paint.Join.ROUND; p.color = color
    val path = Path()
    fun line(vararg v: Int) { path.moveTo(v[0].toFloat(), v[1].toFloat()); for (i in 2 until v.size step 2) path.lineTo(v[i].toFloat(), v[i + 1].toFloat()) }
    when (name) {
      "emoji" -> { path.addCircle(12f, 12f, 10f, Path.Direction.CW); path.addArc(7f, 8f, 17f, 18f, 20f, 140f); line(9, 9, 9, 10); line(15, 9, 15, 10) }
      "theme" -> { path.addCircle(12f, 12f, 10f, Path.Direction.CW); line(12, 2, 12, 22); line(12, 7, 20, 7); line(12, 12, 22, 12); line(12, 17, 20, 17) }
      "globe" -> { path.addCircle(12f, 12f, 10f, Path.Direction.CW); path.addOval(7f, 2f, 17f, 22f, Path.Direction.CW); line(2, 12, 22, 12) }
      "edit" -> { line(9, 3, 15, 3); line(12, 3, 12, 21); line(9, 21, 15, 21); line(6, 8, 2, 12, 6, 16); line(18, 8, 22, 12, 18, 16) }
      "onehand" -> { line(3, 4, 3, 20); line(8, 12, 20, 12); line(12, 8, 8, 12, 12, 16) }
      "numrow" -> { line(5, 8, 8, 5, 8, 19); line(13, 7, 16, 5, 19, 7, 19, 10, 13, 19, 20, 19) }
      "incognito" -> { line(3, 11, 21, 11); line(6, 11, 8, 4, 16, 4, 18, 11); path.addCircle(7f, 17f, 3f, Path.Direction.CW); path.addCircle(17f, 17f, 3f, Path.Direction.CW) }
      "mic" -> { path.addRoundRect(9f, 2f, 15f, 14f, 3f, 3f, Path.Direction.CW); path.addArc(5f, 4f, 19f, 18f, 0f, 180f); line(12, 18, 12, 22) }
      "clip" -> { path.addRoundRect(5f, 4f, 19f, 22f, 2f, 2f, Path.Direction.CW); line(9, 4, 9, 2, 15, 2, 15, 4); line(9, 11, 15, 11); line(9, 16, 15, 16) }
      "left" -> line(15, 5, 8, 12, 15, 19)
      "right" -> line(9, 5, 16, 12, 9, 19)
      "settings" -> { line(3, 6, 21, 6); line(3, 12, 21, 12); line(3, 18, 21, 18); path.addCircle(9f, 6f, 2f, Path.Direction.CW); path.addCircle(16f, 12f, 2f, Path.Direction.CW); path.addCircle(8f, 18f, 2f, Path.Direction.CW) }
      "hide" -> line(5, 9, 12, 16, 19, 9)
      "shift" -> { line(12, 3, 21, 12, 16, 12, 16, 20, 8, 20, 8, 12, 3, 12, 12, 3); if (shift == 2) line(8, 23, 16, 23) }
      "del" -> { line(8, 5, 22, 5, 22, 19, 8, 19, 2, 12, 8, 5); line(11, 9, 17, 15); line(17, 9, 11, 15) }
      "enter" -> { line(20, 5, 20, 13, 5, 13); line(9, 9, 5, 13, 9, 17) }
    }
    c.drawPath(path, p); c.restore(); p.style = Paint.Style.FILL
  }

  private val repeat = object : Runnable {
    override fun run() { used = true; ime.delete(); postDelayed(this, 55) }
  }
  private val hold = Runnable {
    val k = down ?: return@Runnable
    if (k.hint.isNotEmpty()) { used = true; ime.type(k.hint); performHapticFeedback(HapticFeedbackConstants.LONG_PRESS) }
    else if (k.code == " ") { used = true; nextLang() }
  }

  private fun feedback() {
    if (prefs.getBoolean("vibe", true)) performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP)
    if (prefs.getBoolean("sound", false)) ime.getSystemService(AudioManager::class.java).playSoundEffect(AudioManager.FX_KEYPRESS_STANDARD)
  }

  override fun onTouchEvent(e: MotionEvent): Boolean {
    val i = e.actionIndex
    when (e.actionMasked) {
      MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
        if (pointer != -1) release(true)
        pointer = e.getPointerId(i)
        startX = e.getX(i); startY = e.getY(i); lastX = startX; lastY = startY; used = false
        swiping = false; line.reset(); line.moveTo(startX, startY)
        down = keys.firstOrNull { it.r.contains(startX, startY) || (it.r.top > 0 && RectF(it.r).apply { inset(-2.5f * d, -4 * d) }.contains(startX, startY)) }
        if (down != null) { feedback(); fx.add(Triple(startX, startY, now())) }
        if (down?.code == "del") postDelayed(repeat, 400) else postDelayed(hold, prefs.getInt("hold", 350).toLong())
        invalidate()
      }
      MotionEvent.ACTION_MOVE -> {
        val n = e.findPointerIndex(pointer); if (n < 0) return true
        val x = e.getX(n); val y = e.getY(n)
        val first = down?.code ?: ""
        if (mode == 0 && first.length == 1 && first[0].isLetter() && prefs.getBoolean("swipe", true)) {
          line.lineTo(x, y)
          val over = keys.firstOrNull { it.r.contains(x, y) && it.code.length == 1 && it.code[0].isLetter() }?.code
          if (!swiping && over != null && over != first && abs(x - startX) + abs(y - startY) > 30 * d) {
            swiping = true; trail = first; removeCallbacks(hold)
          }
          if (swiping) { if (over != null && !trail.endsWith(over)) trail += over; invalidate() }
        }
        if (down?.code == "del" && startX - x > 40 * d) { removeCallbacks(repeat); ime.deleteWord(); used = true; startX = x }
        if (down?.code == " " && abs(x - lastX) > 14 * d) {
          ime.press(if (x > lastX) KeyEvent.KEYCODE_DPAD_RIGHT else KeyEvent.KEYCODE_DPAD_LEFT)
          lastX = x; used = true; removeCallbacks(hold)
        } else if (mode == 3 && startY in 48 * d..gridEnd()) {
          if (abs(y - startY) > 8 * d) used = true
          if (used) {
            val max = maxOf(0f, ((list().size + 7) / 8) * (width / 8f) - (gridEnd() - 48 * d))
            scroll = (scroll + lastY - y).coerceIn(0f, max); lastY = y; invalidate()
          }
        }
      }
      MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP -> if (e.getPointerId(i) == pointer) release(true)
      MotionEvent.ACTION_CANCEL -> release(false)
    }
    return true
  }

  private fun release(commit: Boolean) {
    removeCallbacks(repeat); removeCallbacks(hold)
    val k = down; down = null; pointer = -1
    if (k != null) lifted[k.code] = now()
    if (commit && swiping) {
      Words.swipe(trail)?.let { ime.swiped(it, shift > 0) }
    } else if (commit && !used) {
      if (k != null) act(k.code)
      else if (mode == 3 && startY in 48 * d..gridEnd()) {
        val cell = width / 8f
        val n = ((startY - 48 * d + scroll) / cell).toInt() * 8 + (startX / cell).toInt()
        list().getOrNull(n)?.let { em ->
          ime.type(em); feedback()
          val old = prefs.getString("recent", "")!!.split(" ").filter { it.isNotEmpty() && it != em }
          if (!prefs.getBoolean("incognito", false)) prefs.edit().putString("recent", (listOf(em) + old).take(32).joinToString(" ")).apply()
        }
      }
    }
    swiping = false
    invalidate()
  }

  private fun go(m: Int) { if (m != 6) ime.stopVoice(); anim = now(); mode = m; scroll = 0f; layoutKeys() }

  private fun act(code: String) {
    if (code.startsWith("clip:")) { clips().getOrNull(code.drop(5).toInt())?.let { ime.type(it); flash = now() }; go(0); return }
    if (code.startsWith("e:")) { ime.edit(code.drop(2)); return }
    if (code.startsWith("sug:")) { ime.pick(code.drop(4)); return }
    if (code.startsWith("tab:")) { tab = tabs.indexOf(code.drop(4)); scroll = 0f; return }
    when (code) {
      "emoji" -> go(3)
      "edit" -> go(5)
      "onehand" -> { prefs.edit().putInt("onehand", (prefs.getInt("onehand", 0) + 1) % 3).apply(); layoutKeys() }
      "numrow" -> { prefs.edit().putBoolean("numrow", !prefs.getBoolean("numrow", false)).apply(); requestLayout(); layoutKeys() }
      "incognito" -> {
        val on = !prefs.getBoolean("incognito", false)
        prefs.edit().putBoolean("incognito", on).apply()
        android.widget.Toast.makeText(ime, if (on) "Incognito on" else "Incognito off", android.widget.Toast.LENGTH_SHORT).show()
      }
      "globe" -> nextLang()
      "abc" -> go(0)
      "sym" -> go(1)
      "more" -> go(2)
      "del" -> ime.delete()
      "enter" -> ime.enter()
      "clip" -> go(4)
      "clear" -> { prefs.edit().remove("clips").apply(); go(4) }
      "mic" -> ime.voice()
      "left" -> ime.press(KeyEvent.KEYCODE_DPAD_LEFT)
      "right" -> ime.press(KeyEvent.KEYCODE_DPAD_RIGHT)
      "hide" -> ime.hide()
      "theme" -> { theme = (theme + 1) % themes.size; prefs.edit().putInt("theme", theme).apply() }
      "settings" -> ime.startActivity(Intent(ime, Setup::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
      "shift" -> {
        val now = System.currentTimeMillis()
        shift = if (now - lastShift < 300) 2 else if (shift == 0) 1 else 0
        lastShift = now; layoutKeys()
      }
      else -> {
        val out = if (mode == 0 && shift > 0) code.uppercase() else code
        if (shift == 1) { shift = 0; layoutKeys() }
        ime.type(out)
      }
    }
  }
}
''')
w(J+'Words.kt', r'''
package com.akhil.ashboard
import android.content.Context
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.math.ln

object Words {
  @Volatile private var list: List<String> = emptyList()
  @Volatile private var set: Set<String> = emptySet()
  @Volatile var lang = ""
  fun load(c: Context, code: String) {
    if (code == lang) return
    lang = code; list = emptyList(); set = emptySet()
    thread {
      val all = runCatching { c.assets.open("words_$code.txt").bufferedReader().readLines() }.getOrDefault(emptyList())
      if (code == lang) { set = all.toHashSet(); list = all }
    }
  }
  fun suggest(w: String): List<String> {
    val l = w.lowercase()
    val out = list.asSequence().filter { it.startsWith(l) && it != l }.take(2).toList()
    return (listOf(l) + out + listOfNotNull(fix(l))).distinct().take(3).map { match(w, it) }
  }
  fun fix(w: String): String? {
    val l = w.lowercase()
    if (l == "i" && lang == "en") return "I"
    if (l.length < 3 || l in set) return null
    return list.firstOrNull { near(l, it) }?.let { match(w, it) }
  }
  private fun match(typed: String, w: String) = if (typed.first().isUpperCase()) w.replaceFirstChar { it.uppercase() } else w
  private fun near(a: String, b: String): Boolean {
    if (abs(a.length - b.length) > 1) return false
    var i = 0
    while (i < a.length && i < b.length && a[i] == b[i]) i++
    if (a.length > b.length) return a.substring(i + 1) == b.substring(i)
    if (a.length < b.length) return a.substring(i) == b.substring(i + 1)
    if (i == a.length) return false
    if (a.substring(i + 1) == b.substring(i + 1)) return true
    return i + 1 < a.length && a[i] == b[i + 1] && a[i + 1] == b[i] && a.substring(i + 2) == b.substring(i + 2)
  }
  fun swipe(path: String): String? {
    var best: String? = null
    var top = -1e9
    list.forEachIndexed { rank, w ->
      if (w.length > 1 && w.first() == path.first() && w.last() == path.last()) {
        var at = 0
        var prev = ' '
        var n = 0
        for (ch in w) {
          if (ch == prev) continue
          at = path.indexOf(ch, at)
          if (at < 0) return@forEachIndexed
          prev = ch; n++
        }
        val score = n * 2.0 - ln(rank + 1.0)
        if (score > top) { top = score; best = w }
      }
    }
    return best
  }
}
''')

import urllib.request, unicodedata
L = []
def add(code, name, rows, shifted=''):
    L.append('|'.join([code, name] + rows.split() + shifted.split()))
for item in 'en:English es:Español:ñ pt:Português:ç it:Italiano nl:Nederlands sv:Svenska:åöä no:Norsk:åøæ da:Dansk:åæø fi:Suomi:åöä is:Íslenska:ðæöþ pl:Polski:łąę cs:Čeština:ěšč sk:Slovenčina:ľšč hu:Magyar:éáő ro:Română:ăîâ hr:Hrvatski:čćž sl:Slovenščina:čšž et:Eesti:õäö lv:Latviešu:āēī lt:Lietuvių:ąčę sq:Shqip:ëç tr:Türkçe:ğüş az:Azərbaycan:əöğ uz:Oʻzbek id:Indonesia ms:Melayu tl:Filipino:ñ vi:TiếngViệt:ăâđêôơư sw:Kiswahili zu:isiZulu xh:isiXhosa so:Soomaali ha:Hausa:ɓɗƙ yo:Yorùbá:ẹọṣ ig:Igbo:ịọụ af:Afrikaans:êë ca:Català:ç eu:Euskara:ñ gl:Galego:ñ ga:Gaeilge:áéí cy:Cymraeg:ŵŷ mt:Malti:ħġż lb:Lëtzebuergesch:ëé eo:Esperanto:ĉĝŭ jv:Jawa su:Sunda rw:Kinyarwanda mg:Malagasy mi:Māori:āēō br:Brezhoneg:ñ'.split():
    a = item.split(':')
    add(a[0], a[1], 'qwertyuiop asdfghjkl' + (a[2] if len(a) > 2 else '') + ' zxcvbnm')
add('fr', 'Français', 'azertyuiop qsdfghjklm wxcvbné')
add('de', 'Deutsch', 'qwertzuiopü asdfghjklöä yxcvbnmß')
for c, n in [('ru', 'Русский'), ('be', 'Беларуская'), ('bg', 'Български'), ('kk', 'Қазақ'), ('ky', 'Кыргыз')]:
    add(c, n, 'йцукенгшщзх фывапролджэ ячсмитьбю')
add('uk', 'Українська', 'йцукенгшщзх фівапролджє ячсмитьбю')
add('sr', 'Српски', 'љњертзуиопш асдфгхјклчћ џцвбнмђж')
add('mk', 'Македонски', 'љњертѕуиопш асдфгхјклчќ зџцвбнмѓж')
add('mn', 'Монгол', 'фцужэнгшүзк йыбөахролдп ячёсмитьвю')
add('el', 'Ελληνικά', 'ςερτυθιοπ ασδφγηξκλ ζχψωβνμ')
add('he', 'עברית', 'קראטוןםפ שדגכעיחלךף זסבהנמצתץ')
add('ar', 'العربية', 'ضصثقفغعهخحجد شسيبلاتنمكط ئءؤرىةوزظذ')
add('fa', 'فارسی', 'ضصثقفغعهخحجچ شسیبلاتنمکگ ظطزرذدپوژ')
add('ur', 'اردو', 'قوعرتےءیہپ اسدفگحجکل زشچطبنمٹڈڑ')
add('hy', 'Հայերեն', 'էթփձջւևրչճ ասդֆգհյկլխծ զղցվբնմշպ', 'ժռեըտքոիօ՞ ուիյաավհկլ զղցվբնմշպ')
add('ka', 'ქართული', 'ქწერტყუიოპ ასდფგჰჯკლ ზხცვბნმ', 'ჭღთ შძჩ ჟ')
add('th', 'ไทย', 'กขคงจฉชซญดตถ ทธนบปผฝพฟภมย รลวศษสหอฮ', 'ะัาำิีึืุู เแโใไ่้๊๋ ์ๆฯฤ')
add('ja', 'ひらがな', 'あいうえおかきくけこ さしすせそたちつてと なにぬねのはひふへほ', 'まみむめもやゆよらり るれろわをんっゃゅょ がぎぐげござじずぜぞ')
# InScript layout, shifted by Unicode block; unassigned code points are dropped
base = ['ौैाीूबहगदजड', 'ोे्िुपरकतचट', 'ंमनवलसय़', 'औऐआईऊभङघधझढ', 'ओएअइउफऱखथछठ', 'ँणऴळशष']
def script(offset, extra=''):
    rows = [''.join(chr(ord(c) + offset) for c in r if unicodedata.name(chr(ord(c) + offset), '')) for r in base]
    rows[2] += extra
    return ' '.join(rows[:3]), ' '.join(rows[3:])
for c, n, o, x in [('hi','हिन्दी',0,''), ('mr','मराठी',0,''), ('ne','नेपाली',0,''), ('bn','বাংলা',0x80,'ৎ'), ('as','অসমীয়া',0x80,'ৰৱৎ'), ('pa','ਪੰਜਾਬੀ',0x100,''), ('gu','ગુજરાતી',0x180,''), ('or','ଓଡ଼ିଆ',0x200,''), ('ta','தமிழ்',0x280,''), ('te','తెలుగు',0x300,''), ('kn','ಕನ್ನಡ',0x380,''), ('ml','മലയാളം',0x400,'')]:
    add(c, n, *script(o, x))
w('app/src/main/assets/langs.txt', '\n'.join(L))
for row in L:
    code = row.split('|')[0]
    try:
        url = 'https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/%s/%s_50k.txt' % (code, code)
        raw = urllib.request.urlopen(url, timeout=20).read().decode('utf-8')
        words = [l.split()[0] for l in raw.splitlines() if l.strip()]
        words = [x for x in words if all(unicodedata.category(ch)[0] in 'LM' for ch in x)]
        w('app/src/main/assets/words_%s.txt' % code, '\n'.join(words[:15000]))
    except Exception:
        print('No dictionary for', code)
assert all(len(r.split('|')) in (5, 8) for r in L)
print(len(L), 'languages')
os.makedirs('app-src/app/src/main/assets/photos', exist_ok=True)
got = 0
for pid in [10, 11, 13, 15, 16, 17, 18, 19, 28, 29, 37, 41, 49, 54, 57, 62, 76, 110, 119, 128, 134, 143]:
    if got == 16: break
    try:
        req = urllib.request.Request('https://picsum.photos/id/%d/720/480.jpg' % pid, headers={'User-Agent': 'ashboard-build'})
        data = urllib.request.urlopen(req, timeout=30).read()
        open('app-src/app/src/main/assets/photos/%d.jpg' % got, 'wb').write(data)
        got += 1
    except Exception as err:
        print('Photo skipped', pid, err)
print(got, 'photos')
print('Ashboard source ready')
