document.addEventListener('DOMContentLoaded', () => {

    // ========================================
    // 🔍 FUNCIONALIDAD DEL BUSCADOR DE VENTAS
    // ========================================

    let searchTimeout;
    const buscarVentaInput = document.getElementById('buscarVenta');
    const searchResultsDiv = document.getElementById('searchResults');
    const ventaSelect = document.getElementById('ventaSelect');
    const productosBody = document.getElementById('productosBody');
    const totalDevueltoSpan = document.getElementById('totalDevuelto');
    const btnGuardar = document.getElementById('btnGuardarDevolucion');
    const motivoInput = document.getElementById('motivo');

    // Evento de búsqueda con debounce
    buscarVentaInput.addEventListener('input', function() {
        const query = this.value.trim();
        
        clearTimeout(searchTimeout);
        
        if (query.length < 2) {
            searchResultsDiv.classList.remove('show');
            searchResultsDiv.innerHTML = '';
            return;
        }
        
        // Mostrar loading
        searchResultsDiv.classList.add('show');
        searchResultsDiv.innerHTML = '<div class="loading-search"><i class="fas fa-spinner fa-spin me-2"></i>Buscando...</div>';
        
        // Esperar 300ms antes de buscar
        searchTimeout = setTimeout(() => {
            fetch(`/devoluciones/buscar-ventas/?q=${encodeURIComponent(query)}`)
                .then(response => response.json())
                .then(data => {
                    mostrarResultados(data.ventas);
                })
                .catch(error => {
                    console.error('Error:', error);
                    searchResultsDiv.innerHTML = '<div class="no-results">Error al buscar</div>';
                });
        }, 300);
    });

    // Mostrar resultados de búsqueda
    function mostrarResultados(ventas) {
        if (ventas.length === 0) {
            searchResultsDiv.innerHTML = '<div class="no-results">No se encontraron ventas</div>';
            return;
        }
        
        let html = '';
        ventas.forEach(venta => {
            html += `
                <div class="search-result-item" data-venta-id="${venta.id}">
                    <div class="result-venta-id">Venta #${venta.id}</div>
                    <div class="result-cliente">${venta.cliente}</div>
                    <div class="result-details">
                        📞 ${venta.telefono} | 📄 ${venta.documento} | 📅 ${venta.fecha} | 💰 ${venta.total}
                    </div>
                </div>
            `;
        });
        
        searchResultsDiv.innerHTML = html;
        
        // Agregar event listeners a los resultados
        document.querySelectorAll('.search-result-item').forEach(item => {
            item.addEventListener('click', function() {
                const ventaId = this.dataset.ventaId;
                seleccionarVentaDesdeBuscador(ventaId);
            });
        });
    }

    // Seleccionar venta desde el buscador
    function seleccionarVentaDesdeBuscador(ventaId) {
        // Ocultar resultados
        searchResultsDiv.classList.remove('show');
        
        // Actualizar el select
        ventaSelect.value = ventaId;
        
        // Disparar el evento change del select para cargar los productos
        ventaSelect.dispatchEvent(new Event('change'));
        
        // Limpiar el input de búsqueda
        buscarVentaInput.value = '';
    }

    // Cerrar resultados al hacer click fuera
    document.addEventListener('click', function(e) {
        if (!buscarVentaInput.contains(e.target) && !searchResultsDiv.contains(e.target)) {
            searchResultsDiv.classList.remove('show');
        }
    });

    // Limpiar select cuando se empiece a buscar
    buscarVentaInput.addEventListener('focus', function() {
        if (ventaSelect.value) {
            ventaSelect.value = '';
        }
    });

    // Limpiar buscador cuando se use el select
    ventaSelect.addEventListener('change', function() {
        if (this.value) {
            buscarVentaInput.value = '';
            searchResultsDiv.classList.remove('show');
        }
    });

    // ===============================
    // 🟦 CARGAR PRODUCTOS DE LA VENTA
    // ===============================
    ventaSelect.addEventListener('change', async () => {
        const ventaId = ventaSelect.value;

        productosBody.innerHTML = '';
        totalDevueltoSpan.textContent = '0.00';
        btnGuardar.disabled = true;

        if (!ventaId) {
            productosBody.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-muted">
                        Seleccione una venta
                    </td>
                </tr>
            `;
            return;
        }

        try {
            // ✅ USA LA RUTA CORRECTA DE DJANGO
            const response = await fetch(`/ventas/${ventaId}/productos/`);
            const data = await response.json();

            if (!response.ok) {
                alert(data.error || 'Error al cargar productos');
                return;
            }

            productosBody.innerHTML = '';

            if (!data.detalles || data.detalles.length === 0) {
                productosBody.innerHTML = `
                    <tr>
                        <td colspan="4" class="text-center text-muted">
                            Esta venta no tiene productos registrados
                        </td>
                    </tr>
                `;
                return;
            }

            data.detalles.forEach(detalle => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${detalle.producto_nombre}</td>
                    <td>${detalle.cantidad}</td>
                    <td>$${parseFloat(detalle.precio_unitario).toFixed(2)}</td>
                    <td>
                        <input
                            type="number"
                            min="0"
                            max="${detalle.cantidad}"
                            value="0"
                            class="form-control cantidad-devuelta"
                            data-producto-id="${detalle.producto_id}"
                            data-precio="${detalle.precio_unitario}"
                            data-cantidad-max="${detalle.cantidad}"
                        >
                    </td>
                `;
                productosBody.appendChild(row);
            });

            // ✅ Habilitar interfaz
            btnGuardar.disabled = false;
            
            // Reiniciar total
            totalDevueltoSpan.textContent = '0.00';

        } catch (err) {
            console.error(err);
            alert('Error al cargar productos de la venta');
        }
    });

    // ==================================
    // 🔢 CALCULAR TOTAL EN TIEMPO REAL
    // ==================================
    productosBody.addEventListener('input', () => {
        let total = 0;
        let hayCantidad = false;

        document.querySelectorAll('.cantidad-devuelta').forEach(input => {
            const cantidad = parseInt(input.value) || 0;
            const precio = parseFloat(input.dataset.precio);

            // Validar que no exceda la cantidad máxima
            const max = parseInt(input.dataset.cantidadMax);
            if (cantidad > max) {
                input.value = max;
            }

            if (cantidad > 0) {
                hayCantidad = true;
                // Calcular con IVA (19%)
                const precioConIva = precio * 1.19;
                total += cantidad * precioConIva;
            }
        });

        totalDevueltoSpan.textContent = total.toFixed(2);
        btnGuardar.disabled = !hayCantidad;
    });

    // ===============================
    // 💾 GUARDAR DEVOLUCIÓN
    // ===============================
    btnGuardar.addEventListener('click', async () => {
        const ventaId = ventaSelect.value;
        const motivo = motivoInput.value.trim();

        if (!ventaId) {
            alert('Selecciona una venta');
            return;
        }

        const items = [];

        document.querySelectorAll('.cantidad-devuelta').forEach(input => {
            const cantidad = parseInt(input.value) || 0;

            if (cantidad > 0) {
                items.push({
                    producto_id: input.dataset.productoId,
                    cantidad: cantidad
                });
            }
        });

        if (items.length === 0) {
            alert('Selecciona al menos un producto a devolver');
            return;
        }

        try {
            const response = await fetch('/devoluciones/crear/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCSRFToken()
                },
                body: JSON.stringify({
                    venta_id: ventaId,
                    motivo: motivo,
                    items: items
                })
            });

            const data = await response.json();

            if (!response.ok) {
                alert('❌ ' + (data.error || 'Error al registrar la devolución'));
                return;
            }

            alert('✅ Devolución registrada correctamente');
            window.location.href = data.redirect;

        } catch (error) {
            console.error(error);
            alert('Error inesperado al registrar la devolución');
        }
    });

});

// ===============================
// 🔐 CSRF TOKEN
// ===============================
function getCSRFToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
           document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='))?.split('=')[1];
}