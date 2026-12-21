# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 16.558 Zeilen · APP_VERSION 5.69
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Stock Brief → render_brief · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():82 · _reload_lock():89 · _stale_opt():94
- L136 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():138 · _boot_config():151 · _monitor_boot():192
- L200 Tasarım sabitleri
- L249 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():254 · _light_fig():266 · _time_x():280 · _smooth_pan():298 · _no_overlap():318 · plot():354 · picked_x():369 · table():384 · button():388 · toggle():392 · lmap():419 · H():424 · _ai_cap_add():442
- L455 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():461 · _qp():514 · _pl_v514():538 · _profile_of_session():556 · _profile_load():587 · _save_state():627 · link():722 · _consume():728 · anchor():749 · reorder_merge():757 · apply_move():769 · move_item():790
- L852 Biçim yardımcıları: safe_url():854 · esc():859 · tr():864 · pct():874 · chg():884 · ext_html():895 · ext_text():901 · ext_row():906 · px_when():911 · pdec():925 · money():935 · big():943 · col():956 · _av_ini():963 · avatar():968 · svg_spark():992 · src_chip():1007 · badge():1015 · seg():1019 · step_head():1044
- L1050 Stil
- L2188 Grafikler: _layout():2190 · _rangebreaks():2200 · handle_chart_event():2230 · apply_pending_tf():2258 · render_big_chart():2267 · candle_label():2296 · price_chart():2304 · compute_tech():2337 · gauge():2363 · pivots():2378
- L2387 Üst bar + arama: render_search():2417 · theme_vars():2545 · theme_css():2559 · panel():2577 · notes_body():2583 · _notify_save():2615 · notify_settings():2630 · notify_pull():2720 · _pulse_live_impl():2757 · _tail_open():2779 · _chart_tail_body():2794 · account_body():2817 · render_sidebar():2868 · _ibkr_card():2900 · render_header():2942 · health_panel():2968
- L2985 BÖLÜM: PİYASALAR: range_controls():2987 · period_stats():3002
- L3017 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3023 · _est_snapshot():3030 · earnings_card():3038 · _ecal_item():3141 · _ecal_slot():3172 · render_earnings_week():3184 · _next_earn_txt():3251 · render_chart_panel():3265 · grade_color():3355 · _grade_cached():3369 · _toggle_ind():3373 · render_tech():3378 · render_sr():3487 · news_link():3520 · news_rows():3529
- L3552 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3554 · list_event():3570 · _wl_set():3581 · watch_list_ui():3590 · _wl_resolve():3627 · _wl_pick():3650 · _wl_label():3666 · render_watchlist_compact():3671 · squarify():3721 · html_treemap():3764 · heat_color():3786 · render_sector_block():3791 · render_sector_map():3809 · _mv_cap_txt():3843 · _ipo_clean():3853 · _ipo_watch():3880 · render_movers():3897 · _toggle_wc():3982 · _world_clock_body():3987 · render_world_clock_block():4007 · _macro_fallback():4028 · _macro_section():4046 · _econ_section():4088 · _econ_mp():4111 · _econ_render():4118 · _econ_poll_impl():4135 · render_piyasalar():4159
- L4239 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4241 · value_bundle():4298 · _pe_hist():4420 · _eps_last_chain():4441 · vp_state():4491 · vp_kwargs():4572 · build_path():4602 · _vg_changed():4615 · _vg_reset():4631 · render_basis():4641 · value_cfg():4677 · _model_kwargs():4786 · fin_bar_chart():4790 · rgba():4808 · _clean():4816 · bar_fig():4820 · line_fig():4851 · eps_proj_fig():4871 · _scatter_pts():4901 · _label_slots():4914 · peer_scatter():4966 · fair_path_chart():5031 · quarter_bar_fig():5121 · _src_badge():5158 · render_quarters():5170 · _cell():5278 · _nm():5300 · _vmark():5305 · render_value():5316 · _vgrid_k():5384 · _vname_html():5390 · _brand_color():5402 · _full_name():5418 · render_value_head():5430 · _qv():5526
- L5538 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5549 · quarters_fig():5555 · _fy_tag():5609 · render_fund_quarters():5614 · _quarter_table():5673 · render_analyst_panel():5731 · _an_rating():5757 · _an_gauge():5765 · _an_chip():5789 · _an_cards():5796
- L5906 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5937 · _fd_close():5941 · _fd_year_cb():5951 · _fd_cat_cb():5961 · _fd_chg():5967 · fd_fig():5979 · render_fund_drill():6026 · render_value_fundamentals():6176 · _sc_chg():6251 · _fund_rest():6257 · fmt_count():6323 · _fy_label():6336 · render_revenue_mix():6343
- L6439 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6444 · _ms():6457 · _rnd():6465 · render_lt_semis():6473 · _si_options():6502 · _si_label():6512 · _si_fmt_sh():6517 · si_data():6525 · render_lt_short():6553 · render_lt_vix():6616 · _quote_box():6630 · render_lt_quote():6638 · render_longterm():6648
- L6717 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6720 · get_regime():6733 · _flt_reset():6744 · cond_editor():6753 · render_filter_editor():6778
- L6809 kayıtlı filtreler: flt_snapshot():6810 · apply_pending_filter():6817 · render_saved_filters():6837 · _seed_journal():6898 · opp_chart():6911
- L6931 YAPAY ZEKA TRADE FIRSATLARI: _pl():6951 · _plf():6955 · st_overlay():6960 · _bar_date():7042 · render_flow_box():7049 · _sbar():7126 · render_market_pulse():7132 · render_sentiment_box():7205 · _pulse_section():7315 · strat_legend():7325 · render_st_focus():7347 · state_style():7425
- L7443 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7550 · bt26_session():7562 · bt26_counts():7572 · bt26_count_line():7581 · bt26_tag():7593 · bt26_detail_html():7603 · render_bt_lessons():7622
- L7680 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7681 · run_ai_scan():7688 · run_strat_scan():7766 · run_ichi_scan():7803 · ai_chart():7839 · push_notes():7866 · strat_steps_html():7909 · conf_checks_html():7920 · render_ai_opps():7945 · _live_pc():8142 · _side_chip():8150 · _side_cell():8161 · render_ai_detail():8166
- L8270 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8281 · toast_later():8286 · flush_toasts():8291 · orders_check():8296 · _demo_sig():8312 · _orders_live_impl():8321 · demo_state():8348 · demo_resolve():8358 · demo_order():8378 · demo_limit():8431 · _log_col():8443 · _demo_actions():8449 · alloc_html():8515 · bot_profit_fig():8532 · _bot_when():8556 · _bots_body():8563 · render_bots_section():8708 · render_demo():8720 · px_step():8730 · result_line():8744 · sltp_inputs():8755 · _next_tp():8815 · orders_editor():8821 · _acct_opt():8867 · _demo_acc_cb():8871 · render_demo_accounts():8878 · _demo_create_form():8906 · _demo_manage():8933 · rc_resolve():9006 · rc_options():9025 · _san():9034 · _is_frac():9038 · risk_size():9043 · render_risk_calc():9066 · breach_html():9183 · _guard_keys():9199 · _guard_cb():9204 · pl_b():9217 · render_risk_panel():9230 · render_pending():9319 · _render_demo_body():9395
- L9749 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9755 · div_settings_ui():9766 · div_guide_html():9821 · div_breakdown_html():9838 · _yf_period():9873
- L9879 Pair Lab: pl_cfg():9886 · pl_pairs():9893 · run_pair_lab():9906 · run_pair_detail():9933 · _pl_token():9945 · _pl_run_cb():9949 · _pl_to_bot_cb():9956 · _pl_kpi_row():9963 · render_pair_lab():9984 · render_pair_detail():10132
- L10210 Momentum rotation: ro_cfg():10215 · ro_universe():10224 · run_rotation():10231 · _ro_to_bot_cb():10248 · render_rotation():10253 · _worker_chip():10397 · _bot_uni_txt():10409 · _bot_size_txt():10416 · _bot_extra_html():10424 · _bot_auto_name():10482 · _bot_size_box():10493 · _flt_card():10501 · render_bot_form():10516 · _bot_form_special():10616 · _bot_add():10686 · render_short():10697 · render_own_filter():10727 · render_journal():10925
- L10985 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10990 · _bt_quick_pick():10999 · _data_token():11005 · bt_cfg():11013 · _bt_xmin():11031 · _bt_reset():11037 · _bt_load():11047 · run_backtest():11080 · _bt_custom_rules():11101 · _bt_strategy_rules():11175 · _bt_strat_cb():11287 · _ichi_preset_cb():11294 · _bt_settings():11309 · _kpi():11368 · _bt_results():11373 · render_backtest():11617
- L11655 BÖLÜM: FOREX & HABERLER: _cal_sync():11660 · _cal_set():11664 · cal_currency_picker():11670 · render_calendar():11696 · render_forex():11771
- L11905 AKIŞ
- L11908 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11924 · _eb_wave():12058 · _entry_bg():12064 · _pw_norm():12101 · _pw_hash():12105 · _pw_check_raw():12111 · _pw_check():12122 · _same():12136 · _norm_email():12140 · _rec():12144 · _users_of():12150 · auth_store():12162 · auth_load():12193 · auth_user():12202 · _auth_write():12208 · auth_upsert():12228 · auth_remove():12250 · auth_save():12257 · owner_key():12262 · _temp_password():12270 · secrets_snippet():12274 · _auth_guard():12286 · _auth_locked():12291 · _auth_fail():12302 · _client_tag():12306 · auth_valid():12316 · is_owner():12337 · _sign_in():12341 · _auth_header():12399 · _auth_msg():12406 · _set_mode():12412 · _btn_link():12419 · _mask_email():12423 · _send_code():12428 · _where_hint():12449 · render_auth():12460 · _render_reset():12595 · _mail_temp_pw():12725 · users_admin():12739 · setup_status():12791 · imprint_html():12846 · render_footer():12892
- L12930 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12935 · _vault_when():12939 · _vault_sum_txt():12947 · _vault_check():12953 · browser_vault():12988 · render_vault_prompt():13029 · storage_line_html():13064 · _fx_loader():13234
- L13253 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13316 · _ai_strat_name():13324 · _ai_bot_kb():13334 · _ai_knowledge():13349 · _ai_looking():13363 · _ai_words():13392 · _ai_screen():13405 · _ai_chips():13452 · _ai_open():13479 · _ai_toggle():13485 · _ai_close():13489 · _ai_chip_cb():13493 · ai_explain():13500 · render_ai_launcher():13594 · _ai_md():13606 · _ai_msgs_html():13625 · ai_panel():13638
- L13694 v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X: _sbi():13786 · _sb_icon_for():13791 · _sb_g():13796 · _sb_pick():13808 · _sb_wl():13822 · sb_bundle():13832 · _sb_intraday():13917 · _sb_theme():13934 · _sb_news_lines():13940 · _sb_spark():13972 · _sb_hero():13987 · _sb_card():14065 · _sb_title():14069 · _sb_first_sentence():14075 · _sb_segments():14081 · _sb_overview():14095 · rb_cur():14292 · _sb_meter():14296 · _sb_adv():14302 · _sb_fund():14348 · _sb_chart():14461 · _sb_gauge():14592 · _sb_tech():14606 · _sb_news_fig():14712 · _sb_news():14766 · _sb_xcard():14869 · _sb_split():14947 · _sb_grok_poll():14959 · render_brief():14967 · main():15164 · _mon():15223 · vtype_choice():15230 · checks_html():15249 · cycle_fig():15261 · _eq_prices():15292 · _demo_eq_series():15306 · yield_fig():15319 · debt_fig():15383 · timing_html():15401 · fair_value_html():15440 · _divst_live():15492 · _pays_dividend():15520 · _div_card():15546 · render_value_model():15561 · _fair_parts():15614 · _value_model_tail():15665 · render_model_drivers():15702 · render_value_future():15782 · _dcf_ok():16055 · _fcf_line():16060 · _dcf_card():16080 · _value_future_tail():16128 · parse_peers():16151 · render_peer_editor():16160 · _quote_card():16200 · _is_fin():16225 · render_value_peers():16234 · render_value_cycle():16384 · render_value_quality():16503

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.69
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_equity_curve():1532 · demo_stats():1632 · demo_open_risk():1645 · guard_default():1664 · guard_cfg():1669 · guard_limit():1691 · guard_period_start():1699 · guard_status():1706 · guard_locked():1729 · guard_eval():1734 · guard_check():1762 · guard_set():1772 · pend_list():1825 · pend_syms():1829 · pend_add():1833 · pend_reserved():1889 · pend_free():1895 · pend_cancel():1900 · pend_hit():1912 · pend_check():1922 · sym_market():1993 · market_label():2006 · _fut_open():2010 · _day_hours():2024 · market_open():2036 · market_next_open():2049 · market_status():2075 · _eq_point():2090 · bot_new():2099 · rot_month():2140 · rot_due():2144 · bot_stats():2149 · us_session_open():2163 · _bars15():2168 · _real():2192
- L2196 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2203 · _pairs_rank():2241 · pairs_auto_list():2270 · bots_collect():2295 · _bot_used():2543 · bots_apply():2556 · _leg_trade():2700 · _pairs_apply():2714 · _rot_apply():2841 · _exit_reason():2920 · trail_spec():2940 · has_orders():2951 · apply_exits():2958 · _live_hit():3011 · orders_tick():3047 · _run_hooks():3120 · bots_tick():3131 · _bots_tick_acct():3146 · check_buzz():3228 · monitor_tick():3268 · worker_beat():3305 · worker_info():3314 · run_worker():3321 · _loop():3353 · start_monitor():3381 · monitor_status():3395

## engine.py — 11.711 Zeilen · ENGINE_VERSION 5.69
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · extend_annual():2749 · cagr():2831 · yoy():2843 · sh_returns():2851 · fin_ratios():2893 · _share_chg():2923 · _money():2935 · _arrow():2946
- L2952 kalite skorları: piotroski():2953 · altman_z():2993 · consistency():3020
- L3053 değerleme: hist_eps_drop():3054 · value_path():3071 · value_sensitivity():3209 · dcf_start_fcf():3230 · dcf():3245 · reverse_dcf():3276 · pe_band():3299
- L3327 döngüsellik: _drawdowns():3328 · cyclicality():3353 · seasonality():3397 · _month_rets():3418 · seasonality_full():3430
- L3462 değer notu: _score_band():3468 · value_grade():3478
- L3571 grafik serileri: pe_series():3572 · pe_series_ttm():3593 · underwater():3644 · altman_contrib():3650 · _med():3716 · _pctl():3721 · _last_ok():3726 · _industry_type():3733 · class_metrics():3748 · _metric_scores():3776 · classify_company():3799
- L3868 iskonto oranı: capm():3869 · wacc_calc():3875 · _shares():3884 · _method():3891 · blend():3901 · _year_end_price():3961
- L3976 1) döngüsel & emtia: normalized_earnings():3977 · pb_roe():4012 · zigzag():4044 · _fy_end():4077 · cycle_timing():4089
- L4228 2) defansif: dividend_stats():4229 · ddm_two_stage():4290 · _trend():4303 · _row_check():4312 · defensive_models():4316 · _bn():4409
- L4419 3) büyüme teknolojisi: target_margin_dcf():4420 · reverse_target_dcf():4442 · ev_sales_regression():4463 · growth_models():4489 · recurring_checks():4548
- L4567 4) sermaye yoğun & donanım: roic_series():4568 · eva_value():4576 · hist_ev_ebitda():4596 · capital_models():4605 · cyclical_checks():4709
- L4737 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4739 · vol_ratio():4784 · price_gaps():4795 · tf_kind():4836 · _ib_row():4845 · _slope_word():4849 · _ma_row():4857 · _rsi_row():4875 · _macd_row():4892 · _stoch_row():4910 · _boll_row():4926 · _dir_row():4951 · _adx_row():4966 · _vol_row():4979 · _atr_row():4995 · _wt_row():5007 · _nw_row():5023 · _zones_row():5039 · _div_row():5066 · _vwap_row():5081 · indicator_board():5108
- L5208 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():5213 · _spread():5218 · merge_quarters():5240 · quarter_path():5273
- L5409 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5415 · sec_fy_ends():5424 · fiscal_quarters():5448 · _med_d():5620 · hist_rev_drop():5625 · hist_cagr():5636 · driver_hist():5644 · driver_trough():5736 · driver_margin_defaults():5744 · driver_defaults():5756 · driver_path():5782 · driver_sensitivity():5977 · setup_geometry():6003 · order_blocks():6079 · volume_spikes():6168 · bot_cfg():6243 · bot_signal_ai():6264 · bot_signal_filter():6308 · bot_slot():6330 · pair_slot():6338 · bot_size():6345 · bot_manage():6366 · ichi_bot_params():6519 · ichi_market_params():6524 · ichi_market_name():6533 · strat_params():6545 · strat_info():6582
- L6766 Doppelter Donchian: donchian_series():6767 · donchian_sim():6793 · _vx_at():6816 · strat_donchian():6828
- L6882 Flagge nach starkem Anstieg: _flag_at():6883 · strat_flag():6921
- L6974 Ichimoku (v5.1): ichimoku_series():6975 · ichi_kumo_ages():6992 · ichi_fresh_trigger():7008 · ichi_grade():7023 · ichi_age_text():7035 · _ichi_ok():7047 · _ichi_trend_ok():7057 · _ichi_bounce():7069 · _ichi_weekly_masks():7082 · _ichi_rule_masks():7105 · _ichi_rule_note():7121 · _ichi_classic():7135 · _ichi_staged_flags():7201 · _ichi_staged():7214 · strat_ichimoku():7296 · ichi_status():7324 · kijun_stop():7359 · cloud_stop():7375
- L7399 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7400 · wavetrend_series():7420 · _wt_cross_up():7431 · _wt_touch():7436 · _wt_sig_at():7440 · strat_wavetrend():7455
- L7499 plan, teyitler, skor: strat_plan():7500 · _weekly():7606 · _ck():7624 · check_15m():7633 · checks_score():7644 · strat_checks():7655 · _strat_score():7929 · strat_evaluate():7933 · strat_apply_15m():7963 · strat_summary():7975 · strat_fresh():8001 · bot_signal_strat():8013 · channel_stop():8085
- L8099 grafikte çizim: _steps():8100 · strategy_geometry():8110
- L8346 backtest: describe_strategy():8352 · _bt_ichi_staged():8399 · backtest_strategy():8524 · cmf():8769 · momentum():8778 · vw_macd():8783 · div_inds():8845 · div_ind_text():8851 · div_series():8862 · div_context():8896 · _div_at():8915 · div_scan():8984 · div_signal_at():8998 · div_pack():9018 · div_targets():9040 · _div_hit_rows():9054 · strat_divergence():9067 · div_many():9154 · div_ind_stats():9183 · pair_key():9303 · pair_parse():9307 · pair_cfg():9321 · eg_pvalue():9339 · _ols():9352 · adf_t():9362 · half_life():9382 · eg_test():9397 · _pair_idx():9411 · pair_frame():9420 · pair_zscore():9432 · pair_backtest():9462 · pair_verdict():9562 · pair_analyze():9593 · pair_rank_key():9627 · pair_signal_live():9636 · rot_cfg():9698 · rot_universe():9714 · rot_frame():9727 · rot_scores():9746 · rot_pick():9782 · _month_last():9799 · _rot_risk_on():9807 · rot_backtest():9817 · rot_rank():9908 · _first_ok():9956 · _clamp():9964 · _bitem():9968 · core_inputs():9973 · _mult():10062 · core_models():10077 · _in_band():10157 · merge_methods():10161 · value_label():10183
- L10195 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():10238 · yoy_weekly():10249 · _nearest():10272 · si_frame():10283 · si_kpis():10340 · _ts_naive():10376 · _split_factor():10381 · si_split_adjust():10390 · _anchor_curve():10433 · si_fill():10445
- L10531 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10563 · vol_regime():10571 · session_state():10616 · _et_index():10645 · c15_timing():10653 · bt26_plan():10693 · _bt_row():10723 · bt26_apply():10727
- L10886 v5.67 — Stock Brief: Faktor-Noten, sechs Eigenschaften, technisches Bild mit Zonen / Retest: grade_letter():10901 · _num_ok():10911 · _interp():10915 · _clip():10927 · _wmean():10931 · _pchg():10938 · _nz():10942 · brief_quarters():10946 · ttm_at():10963 · _naive():11001 · momentum_score():11010 · valuation_score():11044 · growth_score():11076 · profit_score():11094 · revisions_score():11114 · factor_grades():11145
- L11192 Eigenschaften (Traits): _tone_of():11193 · brief_traits():11197
- L11428 technisches Bild: _flip_zones():11429 · chart_read():11472
- L11669 Kurzfassung, Bull / Bear: brief_bull_bear():11670

## mock_data.py — 7.050 Zeilen · DATA_VERSION 5.69
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():127 · _num():136 · _g():144
- L153 Sembol evreni: _build_names():318 · company_name():342 · company_sector():346 · logo_url():350 · logo_state():365 · _logo_probe():373 · logo_check():392 · _logo_pool():408 · _seed():416
- L421 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():433 · _synth():445
- L468 Düşük seviye çekiciler: _clean_ohlc():470 · _split_batch():490 · _download():517 · _batch_short():531 · _batch_long():536 · _split_map():540 · _div_map():550 · get_history_max():563 · get_history():580 · get_ohlc():599 · _synth_intraday():611 · get_intraday():642 · get_live_tail():670 · add_emas():710
- L719 Fiyat özetleri (toplu): _ts_in():731 · us_hours():741 · _prev_session():759 · _et_min_de():769 · ext_window():776 · live_window():794 · live_merge():810 · us_regular_open():837 · ext_eligible():844 · market_phase():853 · _ext_phase_of():872 · _batch_ext():892 · _batch_ext5():899 · _ext_pick():905 · get_ext_quotes():977 · _ext_raw():1011 · get_ext():1029 · live_detail():1050 · binance_symbol():1069 · _utc_day():1076 · binance_daily():1084 · finnhub_quote():1111 · alt_quote():1136 · price_check():1142 · get_quotes():1155 · _batch_live():1198 · get_live_quotes():1202 · get_quote():1228 · _mock_index_item():1239 · get_index_summary():1248
- L1267 Şirket / sembol detayı: _fi_get():1269 · _ts():1285 · _type_desc():1298 · _real_detail():1305 · _mock_detail():1379 · get_company_detail():1412
- L1425 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1434 · _age():1439 · _thumb_url():1450 · _parse_news_item():1461 · get_company_news():1496 · get_watchlist_news():1512 · _search_news():1526 · _top_score():1561 · _top_pick():1569 · get_forex_news():1589
- L1636 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1658 · _calendar_all():1663 · _cal_tokens():1740 · cal_num():1747 · cal_eval():1760 · _tv_fmt():1774 · _tv_calendar():1789 · _attach_actuals():1824 · get_calendar_rows():1863
- L1912 Makro şerit, pariteler: _series_or_synth():1914 · get_macro_strip():1922 · fx_all():1944 · fx_pairs():1948 · fx_pair_for_symbol():1952 · fx_symbol():1957 · fx_meta():1961 · get_fx_list():1968 · get_fx_history():1980
- L1988 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1990 · get_sector_performance():1994 · get_sector_month_perf():2001 · get_sector_constituents():2016
- L2031 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():2034 · get_earnings_map():2053 · earnings_days():2073
- L2085 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():2087 · _fallback_movers():2100 · get_top_movers():2107 · get_top_losers():2119 · _mv_queries():2146 · _mv_screen():2169 · _mv_trending():2189 · mv_region():2205 · _mv_row():2215 · _mv_fill_ext():2244 · _mv_mock_pool():2295 · get_mover_pool():2313 · mv_default_session():2343 · mv_live():2350 · rank_movers():2369 · get_movers():2400
- L2412 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2419
- L2426 Yaklaşan IPO'lar: _mock_ipos():2428 · get_upcoming_ipos():2442
- L2519 Fear & Greed (CNN): _fg_label():2521 · get_fear_greed():2540
- L2562 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2565
- L2623 Sembol arama (yerel + Yahoo Search): _local_type():2629 · search_symbols():2644
- L2674 Teşhis: get_data_health():2677 · _num_money():2706 · _nasdaq_screener():2722 · _snapshot_fallback():2737 · get_market_snapshot():2757 · get_daily_batch():2789 · get_intraday_batch():2810 · _rss_fetch():2839 · _rss_to_items():2871 · _yahoo_rss():2900 · _google_rss():2909 · _dedupe_news():2917
- L2928 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2930 · get_statements():2946 · _fiscal_year0():2965 · _pct_val():2978 · get_analyst():2986 · get_dividends():3166 · _div_disk():3216 · _yh_chart_month():3247 · get_yield_px():3275 · get_risk_free():3304 · peer_group():3318 · is_cyclical_industry():3326 · peer_universe():3331 · peer_source():3357 · get_peers():3371 · usd_rate():3404 · _okv():3441 · _info_safe():3449 · _px_for():3470 · _snap_cap():3487 · _val_from_info():3499 · _val_fill():3544 · get_valuation():3629 · _val_alt():3668 · _val_empty():3720 · _val_disk():3725 · peer_refill():3748 · get_valuations():3777 · sec_ua():3827 · sec_status():3831 · _sec_down():3836 · _sec_get():3842 · sec_pack():3866 · sec_unpack():3873 · _sec_mirror():3881 · sec_mirror():3893 · _sec_cik_map():3902 · sec_cik():3917 · _sec_filings():3927 · _local():3944 · sec_parse_instance():3948 · sec_parse_labels():3988 · _humanize():4022 · _sec_label():4034 · _days():4045 · sec_revenue_breakdown():4052 · sec_kpis():4123 · _sec_folder():4187 · _sec_filing_data():4192 · get_revenue_breakdown():4219 · _rev_breakdown_direct():4238
- L4290 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4293
- L4393 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4396 · _sec_instant_series():4537 · _sec_periods():4588 · get_sec_quarterly():4602 · _sec_metric_series():4654 · _sec_facts_pack():4694 · get_av_quarterly():4759 · get_yf_quarterly_fin():4802 · _f_or_none():4856 · us_today():4861 · _nasdaq_earn_day():4865 · _finnhub_earn():4906 · earnings_week_start():4928 · get_earnings_week():4938 · _earn_scan():4957 · _yf_earn_dates():4969 · earnings_verdict():4991 · _earnings_info():5001 · get_earnings_info():5138 · uw_token():5178 · uw_status():5182 · _uw_get():5186 · get_uw_darkpool():5211 · text_sentiment():5305 · _mentions():5328 · _reddit_token():5345 · _reddit_posts():5362 · get_reddit_trending():5400 · _stocktwits():5424 · x_token():5453 · _gate_ok():5462 · _gate_fail():5467 · _gate_ok_reset():5474 · _gate_msg():5478 · _x_posts():5486 · finnhub_key():5521 · _finnhub_social():5525 · _score_posts():5577 · sentiment_label():5599 · hype_level():5605 · _social_sentiment():5620 · get_sentiment():5720 · sentiment_reset():5738 · news_text_score():5814 · news_type():5828 · _nitem():5840 · alphavantage_key():5852 · brave_key():5856 · _rss_news():5860 · _gated():5876 · _news_google():5894 · _news_yahoo():5900 · _news_sa():5905 · _news_nasdaq():5910 · _news_finnhub():5914 · _news_av():5935 · _brave_get():5969 · _brave_ts():5974 · _news_brave():5990 · _x_web():6006 · _sec_8k():6030 · get_wsb_top():6076 · get_stocktwits_trending():6095 · _news_scan():6114 · _news_pulse():6157 · get_news_pulse():6201 · _rate_score():6220 · hype_index():6225 · overall_sentiment():6298 · get_market_pulse():6313 · market_pulse_reset():6332 · _sec_ttm():6350 · _sec_annual():6390 · get_latest_basis():6404
- L6473 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6518 · _finra_sym():6535 · finra_rows():6539 · _finra_si():6557 · get_share_profile():6587 · si_settlements():6636 · _mock_si():6651 · get_short_interest():6668 · si_schedule():6701
- L6714 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6719 · _mock_vix_bars():6738 · get_vix():6757
- L6772 v5.67 — Stock Brief: Insider (Form 4 über Yahoo), von Optionen eingepreiste Bewegung, X über Grok (xAI): get_insiders():6776 · implied_move():6804 · xai_key():6837 · _grok_prompt():6851 · _grok_text():6863 · _grok_fetch():6878 · _grok_job():6937 · grok_x():6950
- L6983 v5.69 — Schneller laden: alle Daten einer Aktie parallel vorladen, Watchlist im Hintergrund vorwärmen: _pf_jobs():6993 · _pf_run():7010 · prefetch_symbol():7017 · prefetch_bg():7026

## chart.py — 3.527 Zeilen · CHART_VERSION 5.69 · UI_VERSION 5.69
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1822 · world_clock():1836
- L1854 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1959 · session_radar():1973
- L1985 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2699 · semis_html():2704 · si_html():2709 · _ms_lt():2715 · _lt_ser():2723 · vix_data():2728 · vix_html():2775 · econ_html():3373 · _nokbd_sel():3446 · macro_available():3453 · macro_map():3457 · render_chart():3467 · check_alerts():3491 · alert_text():3525

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.69
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.69
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.69
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.69
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 471 Zeilen · AI_VERSION 5.69
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L320 sözlük: glossary():400
- L411 ana giriş: _norm_hist():412 · ask():427

## backtest_app.py — 934 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():27
- L125 Speicher, Daten, Zugang: _secret():126 · get_store():136 · _store_for():143 · _pending_local():150 · local_copy_box():161 · _yahoo():182 · CachedYahoo [class]:186 · get_source():196 · _intraday():204 · CachedIntraday [class]:209 · get_intraday():232 · gate():239
- L253 Formatierung: fmt():254 · cls():266 · badge():276
- L282 Formular: _opt():283 · _decimals():290 · group_inputs():295 · form():320 · _load_rec_cached():468 · load_rec():473 · ledger_df():479
- L487 Ergebnisse: metrics_table():488 · equity_chart():515 · dd_chart():527 · regime_tables():541 · trade_log():591 · hold_tab():612 · _chart_payload():666 · chart_tab():670 · model_note():698 · show_result():732 · run_now():827 · intro():844 · history_view():863 · run_picker():881 · main():908

## btlab/config.py — 746 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():52 · _n():57 · _i():62
- L66 strateji parametreleri (engine sınırlarıyla aynı)
- L267 filtreler
- L334 çıkışlar: strat_label():467 · spec_of():471 · field():475 · is_crypto():485 · visible():493 · _cast():512 · _num():528 · norm_group():536 · _compat():556 · default_cfg():588 · normalize():598 · clean_tickers():622 · flatten():631 · diff():644 · primary():655 · describe():675 · nice_key():683 · fmt_num():689 · nice_val():696 · cfg_hash():714 · _active():719 · summary():732

## btlab/universe.py — 221 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · offline_lists():121 · _cached():141 · resolve():150 · _done():216

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 590 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():27 · variants():38 · strat_params():47 · make():87 · _Base [class]:96 · Gen [class]:148 · _disk_path():411 · disk_get():420 · disk_put():436 · AIGen [class]:451 · ichimoku_tv():542 · tv_tag():557 · asof_true():561 · plan():569

## btlab/paper.py — 364 Zeilen
Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen
- L1 Anfang: vix_symbols():38 · vix_ctx():42 · params():51 · _ema():64 · PaperGen [class]:68

## btlab/exits.py — 446 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · simulate():33 · _cloud_shown():314 · _cloud_stop_name():337 · _g():367 · _trail_name():374 · why_text():400

## btlab/filters.py — 220 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():18 · Market [class]:35 · allow():134 · vol_scale():194 · regime_size():203

## btlab/sim.py — 710 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen_key():35 · _make_one():41 · _prewarm():50 · _gen():118 · warm_bars():137 · mday():146 · _sig_daily():151 · _noop():157 · run():161 · _intra_warn():427 · _realized_vol():444 · _sizing_run():450 · _side_kpis():458 · _mark_taken():470 · _vol_at():476 · _rank_inputs():483 · _rank_cv():489 · _when():501 · _trade():505 · trades_frame():629 · _checks():636 · _warnings():665 · _seal():677 · verdict():689

## btlab/metrics.py — 435 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():27 · norm_ppf():31 · _live():59 · _gross():66 · daily_book():78 · _unit_path():128 · _num():156 · rank_day():164 · risk_returns():189 · _ret_path():253 · vol_returns():282 · side_returns():344 · returns():363 · kpis():368 · exposure():402 · deflated_sharpe():421

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 171 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · execution():99 · data_quality():140 · sample_size():155 · market_builder():162

## btlab/chartdata.py — 516 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():31 · _r():38 · _s():42 · _Win [class]:47 · _labels():77 · _stock_state():84 · _decimals():95 · _indicators():100 · _shapes():249 · _bar_ts():283 · build():290 · chart_height():498 · html():503 · frame_height():513

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 146 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

