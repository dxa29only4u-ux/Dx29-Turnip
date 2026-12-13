package com.dx29.turniplauncher

import android.app.Activity
import android.os.Bundle
import android.graphics.Color
import android.view.ViewGroup
import android.widget.*

class MainActivity : Activity() {
    private val prefs by lazy { getSharedPreferences("dx29_settings", MODE_PRIVATE) }
    private val presets = listOf(
        "Balanced" to "Default settings; prioritizes consistent behavior.",
        "Performance" to "Lightweight launcher profile; does not overclock hardware.",
        "Compatibility" to "Conservative profile for troubleshooting launch issues."
    )

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(12, 16, 24)
        window.navigationBarColor = Color.rgb(12, 16, 24)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 28, 24, 24)
            setBackgroundColor(Color.rgb(12, 16, 24))
        }
        root.addView(TextView(this).apply { text = "DX29 TURNIP"; textSize = 26f; setTextColor(Color.WHITE) })
        root.addView(label("Launcher profiles for NUNS 4 Android native port"))
        root.addView(space(20))
        root.addView(label("PERFORMANCE PROFILE"))
        val spinner = Spinner(this)
        spinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item, presets.map { it.first })
        val saved = prefs.getInt("preset", 0).coerceIn(presets.indices)
        spinner.setSelection(saved)
        root.addView(spinner)
        val description = label(presets[saved].second)
        root.addView(description)
        spinner.onItemSelectedListener = object : android.widget.AdapterView.OnItemSelectedListener {
            override fun onNothingSelected(parent: android.widget.AdapterView<*>?) = Unit
            override fun onItemSelected(parent: android.widget.AdapterView<*>?, view: android.view.View?, position: Int, id: Long) {
                description.text = presets[position].second
                prefs.edit().putInt("preset", position).apply()
            }
        }
        root.addView(space(18))
        root.addView(Button(this).apply {
            text = "SAVE PROFILE"
            setOnClickListener {
                prefs.edit().putInt("preset", spinner.selectedItemPosition).apply()
                Toast.makeText(this@MainActivity, "Profile saved", Toast.LENGTH_SHORT).show()
            }
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        root.addView(space(20))
        root.addView(label("DEVICE INFORMATION"))
        root.addView(label("Android: ${android.os.Build.VERSION.RELEASE} (API ${android.os.Build.VERSION.SDK_INT})"))
        root.addView(label("SoC / GPU detection: planned"))
        root.addView(space(18))
        root.addView(label("NOTE"))
        root.addView(label("Initial launcher shell only. Profiles are stored locally; they do not modify GPU drivers, kernel settings, game files, or guarantee higher FPS. Game launch integration and verified tuning require the target game's package name and runtime interface."))
        setContentView(ScrollView(this).apply { addView(root) })
    }

    private fun label(value: String) = TextView(this).apply {
        text = value; textSize = 14f; setTextColor(Color.rgb(205, 213, 224)); setPadding(0, 10, 0, 10)
    }
    private fun space(height: Int) = android.view.View(this).apply { layoutParams = LinearLayout.LayoutParams(1, height) }
}
