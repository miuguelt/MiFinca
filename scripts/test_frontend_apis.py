#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Prueba de APIs Frontend - VillaLuz
====================================

Verifica que los endpoints consumidos por los hooks React
están respondiendo correctamente con los datos poblados.

Uso:
    python test_frontend_apis.py [--verbose]

Autor: DevBrain System
Fecha: 2026-04-29
"""

import sys
import os
import json
import requests
import argparse
from urllib.parse import urljoin

# Configuración
BASE_URL = "http://localhost:5000"  # Ajustar según configuración
API_PREFIX = "/api/v1"

def test_endpoint(name: str, method: str, endpoint: str, params: dict = None, expected_status: int = 200):
    """Probar un endpoint"""
    url = urljoin(BASE_URL, API_PREFIX + endpoint)
    
    try:
        if method == 'GET':
            response = requests.get(url, params=params, timeout=10)
        elif method == 'POST':
            response = requests.post(url, json=params, timeout=10)
        else:
            return {'name': name, 'status': 'ERROR', 'error': f'Método {method} no soportado'}
        
        success = response.status_code == expected_status
        
        result = {
            'name': name,
            'status': 'OK' if success else 'FAIL',
            'status_code': response.status_code,
            'url': url,
        }
        
        if success:
            try:
                data = response.json()
                if isinstance(data, list):
                    result['count'] = len(data)
                elif isinstance(data, dict):
                    result['keys'] = list(data.keys())[:5]  # Primeras 5 keys
            except:
                pass
        else:
            result['error'] = response.text[:200]
        
        return result
        
    except requests.exceptions.ConnectionError:
        return {'name': name, 'status': 'ERROR', 'error': 'No se pudo conectar al servidor'}
    except Exception as e:
        return {'name': name, 'status': 'ERROR', 'error': str(e)}

def run_api_tests(verbose: bool = False):
    """Ejecutar todas las pruebas de APIs"""
    print("="*70)
    print("🧪 PRUEBA DE APIs FRONTEND - VILLALUZ")
    print("="*70)
    print(f"Base URL: {BASE_URL}")
    print(f"API Prefix: {API_PREFIX}")
    print("="*70)
    
    # Tests para Milk Production
    tests = [
        # Milk Production APIs
        ('MilkProduction - Listar', 'GET', '/milk-production', {'finca_id': 1}),
        ('MilkProduction - Por Animal', 'GET', '/milk-production/animal/1', {}),
        ('MilkProduction - Resumen Diario', 'GET', '/milk-production/summary/daily', {'finca_id': 1}),
        
        # Financial APIs
        ('Financial - Listar Transacciones', 'GET', '/financial/transactions', {'finca_id': 1}),
        ('Financial - Resumen', 'GET', '/financial/transactions/summary', {'finca_id': 1}),
        
        # Reproduction APIs
        ('Reproduction - Listar Eventos', 'GET', '/reproduction/events', {'finca_id': 1}),
        ('Reproduction - Historial Animal', 'GET', '/reproduction/events/animal/1', {}),
        ('Reproduction - Resumen', 'GET', '/reproduction/events/summary', {}),
        ('Reproduction - Partos Pendientes', 'GET', '/reproduction/events/pending-births', {}),
        ('Reproduction - Alertas de Celo', 'GET', '/reproduction/events/heat-alerts', {}),
        ('Reproduction - Listar Crías', 'GET', '/reproduction/offspring', {}),
        
        # Inventory APIs
        ('Inventory - Listar Lotes', 'GET', '/inventory/lots', {'finca_id': 1}),
        ('Inventory - Movimientos', 'GET', '/inventory/movements', {'finca_id': 1}),
        ('Inventory - Resumen', 'GET', '/inventory/summary', {}),
        ('Inventory - Alertas', 'GET', '/inventory/alerts', {}),
        
        # Animal Images
        ('AnimalImages - Listar', 'GET', '/animal-images', {'finca_id': 1}),
        
        # User Finca
        ('UserFinca - Listar', 'GET', '/user-finca', {'finca_id': 1}),
    ]
    
    results = []
    for name, method, endpoint, params in tests:
        result = test_endpoint(name, method, endpoint, params)
        results.append(result)
        
        icon = '✅' if result['status'] == 'OK' else '❌' if result['status'] == 'FAIL' else '⚠️'
        print(f"{icon} {name}")
        
        if verbose or result['status'] != 'OK':
            print(f"   URL: {result.get('url', 'N/A')}")
            print(f"   Status: {result.get('status_code', 'N/A')}")
            
            if 'count' in result:
                print(f"   Registros: {result['count']}")
            if 'keys' in result:
                print(f"   Keys: {', '.join(result['keys'])}")
            if 'error' in result:
                print(f"   Error: {result['error']}")
            print()
    
    # Resumen
    print("="*70)
    print("📊 RESUMEN DE PRUEBAS")
    print("="*70)
    
    ok = len([r for r in results if r['status'] == 'OK'])
    fail = len([r for r in results if r['status'] == 'FAIL'])
    error = len([r for r in results if r['status'] == 'ERROR'])
    
    print(f"✅ Exitosas: {ok}/{len(results)}")
    print(f"❌ Fallidas: {fail}/{len(results)}")
    print(f"⚠️  Errores: {error}/{len(results)}")
    
    if fail > 0:
        print("\n❌ APIs con problemas:")
        for r in results:
            if r['status'] == 'FAIL':
                print(f"  - {r['name']}: HTTP {r.get('status_code', 'N/A')}")
    
    if error > 0:
        print("\n⚠️  APIs con errores de conexión:")
        for r in results:
            if r['status'] == 'ERROR':
                print(f"  - {r['name']}: {r.get('error', 'Unknown')}")
    
    print("="*70)
    
    return results

def main():
    parser = argparse.ArgumentParser(description='Prueba de APIs Frontend')
    parser.add_argument('--verbose', '-v', action='store_true', help='Mostrar detalles de cada prueba')
    parser.add_argument('--url', type=str, default=BASE_URL, help='URL base del backend')
    
    args = parser.parse_args()
    
    global BASE_URL
    if args.url:
        BASE_URL = args.url
    
    results = run_api_tests(verbose=args.verbose)
    
    # Guardar resultados
    with open('api_test_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print("\n💾 Resultados guardados en: api_test_results.json")

if __name__ == '__main__':
    main()
